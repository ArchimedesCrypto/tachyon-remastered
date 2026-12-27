"""Small Job Board cards, batch A. Render from independent studio assets only.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/briefings_small_a.py -- all
Select individual stems or add --draft for proofs. Host Python with Pillow reduces
the private 3840 x 2880 masters to the board resolution.
"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random
import subprocess
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.studio import briefing, celestial, stage  # noqa: E402
from tools.studio.briefings_arena import transit  # noqa: E402
from tools.studio.briefings_faithful_a import Sky, frame, hull_plates, repaint, sun, turn  # noqa: E402
from tools.studio.briefings_faithful_b import beam, burst, fleet, instance, paint  # noqa: E402
from tools.studio.briefings_galspan import BLACK, clouds, engines, gate_projectors, pass_gate, plasma  # noqa: E402
from tools.studio.briefings_story import sky  # noqa: E402
from tools.studio.parts import Kit  # noqa: E402
from tools.studio.scrub import strip_png_text  # noqa: E402

WORK = ROOT / ".local/briefing-review"
OUTPUT = briefing.STUDIES / "briefings_small_a/r01"
AMBER = (1, 0.32, 0.012)
VIOLET = (0.14, 0.025, 0.51)
STEEL = (0.26, 0.24, 0.23)


def mystery(s):
    sky(
        s,
        87,
        (0.19, 0.47, 0.42, 0.61, (0.12, 0.27, 0.6)),
        (0.66, 0.54, 0.65, 0.33, (0.27, 0.035, 0.4)),
        stars=0,
    )
    instance(s, gate_projectors(), (0.505, 0.49), 0.56, 0, (0.15, -1, -0.08), -21)
    plasma(s, (0.505, 0.49), 0.39, -9, True)
    briefing.light(s, (0.83, 0.8, 0.93), (0.52, 0.41, 1))


def light(s, power=7, warm=(1, 0.9, 0.8), rim=(0.53, 0.68, 1)):
    sun(s, "Key", (-5, -3, 7), power, warm)
    sun(s, "Bounce", (5, -4, -2), power * 0.19, (0.79, 0.84, 1))
    sun(s, "Rim", (2, 4, 3), power * 0.85, rim)


def hull(s, key, box, view, roll=0, depth=0, color=STEEL, saturation=0.24, jet=None):
    """Fit projected width around the box centre in lower-left frame coordinates."""
    root, meshes = briefing.model(key)
    repaint(meshes, {"*": (tuple(c * 4 for c in color), saturation, 1)})
    frame(s, root, meshes, turn(s, view, roll), box, depth)
    if jet:
        for anchor in root.children:
            if anchor.name.startswith("anchor.exhaust"):
                briefing.plume(anchor, *jet)
    return root


def ray(s, a, b, color=AMBER, width=0.004, depth=-27):
    start, span = celestial.plane(s, *a, depth)
    end, _ = celestial.plane(s, *b, depth)
    beam(s.collection, start, end, width * span, width * span, paint("Pulse", color, 0, 28))


def flare_cloud(s, x, y, radius):
    clouds(
        s,
        98,
        (x, y),
        radius,
        (BLACK, (0.026, 0.007, 0.003), (0.18, 0.054, 0.012), (0.83, 0.32, 0.046), (2.8, 1.56, 0.45)),
        0.39,
        0.16,
    )


def wing(s):
    flare_cloud(s, 0.89, 0.53, 0.42)
    for box, view, angle, depth in [
        ((0.035, 0.11, 0.54, 0.66), (1, -10, 5), 32, 0),
        ((0.63, 0.34, 1, 0.7), (-1, -10, 5), -24, 24),
    ]:
        hull(s, "kite", box, view, angle, depth, (0.33, 0.34, 0.37), 0.5, (3, 0.44))
    light(s, 7, rim=(1, 0.44, 0.13))


def pair(s, x, y, d):
    planet, _ = celestial.globe(
        s,
        36,
        x,
        y,
        d,
        224,
        (0.039, 0.072, 0.118),
        (0.068, 0.14, 0.165),
        (0.205, 0.27, 0.39),
        (0.07, 0.15, 0.29),
        True,
    )
    moon, _ = celestial.globe(
        s,
        85,
        x + 0.14,
        y + 0.16,
        0.119,
        102,
        (0.12, 0.105, 0.082),
        (0.33, 0.29, 0.16),
        (0.68, 0.66, 0.45),
        (0.063, 0.05, 0.027),
    )
    for body in (planet, moon):
        for node in body.active_material.node_tree.nodes:
            if node.type == "VECT_MATH" and node.operation == "DOT_PRODUCT" and not node.inputs[1].is_linked:
                node.inputs[1].default_value = (-0.95, -0.32, 0.22)
            if node.type == "EMISSION":
                node.inputs[1].default_value = 0.68 if body == moon else 0.62
    planet.rotation_euler.x = 0.24
    planet.rotation_euler.y = 1.18


def flagship(s):
    sky(s, 16, stars=0.05)
    pair(s, 0.17, 0.705, 0.75)
    hull(
        s,
        "galspan_carrier",
        (0.128, 0.15, 0.992, 0.528),
        (10, -5, 0.3),
        -6,
        color=(0.19, 0.26, 0.26),
        saturation=0.41,
    )
    light(s, 7.5)


def cruiser(s):
    sky(
        s,
        26,
        (0.52, 0.18, 0.68, 0.27, (0.25, 0.007, 0.16)),
        (0.45, 0.48, 0.55, 0.48, (0.009, 0.007, 0.19)),
        stars=0.08,
    )
    hull(
        s,
        "galspan_cruiser",
        (0.14, 0.25, 0.89, 0.77),
        (7, -11, 10),
        10,
        color=(0.25, 0.24, 0.26),
        jet=(13, 1),
    )
    light(s, 9, (1, 0.88, 0.89), (0.91, 0.48, 0.45))


def crossfire(s):
    sky(s, 32, stars=0.17)
    hull(s, "bora_destroyer", (0.12, -0.19, 1.73, 0.58), (10, -1, 2), -4, -17, (0.19, 0.118, 0.081))
    hull(s, "galspan_destroyer", (-0.06, 0.48, 0.795, 0.86), (-10, -4, 5), -9, 22, (0.36, 0.29, 0.27))
    for a, b in [((0.213, 0.69), (0.37, 0.41)), ((0.591, 0.73), (0.615, 0.49))]:
        ray(s, a, b, width=0.009, depth=-39)
        burst(s, b, 0.22, -41, 1300, True)
    burst(s, (0.014, 0.718), 0.156, 4, 600, True)
    light(s, 6, (1, 0.79, 0.7), (0.9, 0.64, 0.49))


def pursuit(s):
    sky(s, 51, (0.72, 0.29, 0.48, 0.39, VIOLET), (0.65, 0.74, 0.34, 0.26, (0.12, 0.041, 0.49)), stars=1.7)
    for box, view, roll, depth in [
        ((0.091, 0.105, 0.681, 0.526), (-10, 5, 4), 20, 0),
        ((0.49, 0.61, 0.955, 0.895), (-10, 4, 4), -11, 40),
    ]:
        root = hull(s, "shuttle_medium", box, view, roll, depth, (0.15, 0.15, 0.145), 0.25)
        # The shuttle study marks only the starboard pod. Mirror its drive
        # socket to fire both jets and give the nozzles the same blue burn.
        for obj in root.children_recursive:
            if obj.type == "MESH" and obj.active_material.name.partition(".")[0] == "Drive":
                obj.active_material = paint("Ion", (0.09, 0.44, 1), 0, 8)
        nozzle = next(o for o in root.children if o.name.startswith("anchor.exhaust"))
        for side in (-1, 1):
            socket = stage.item("Nozzle", None, s.collection)
            socket.parent = root
            socket.location = nozzle.location
            socket.location.x *= side
            briefing.plume(socket, 3.35, 1.14)
            nodes = bpy.context.object.active_material.node_tree.nodes
            ramp = next(n for n in nodes if n.type == "VALTORGB")
            for stop, rgb in zip(
                ramp.color_ramp.elements, [(0.33, 0.86, 1), (0.039, 0.32, 1), (0.002, 0.014, 0.71)]
            ):
                stop.color = (*rgb, 1)
    ray(s, (-0.05, 0.935), (0.386, 0.7), (0.63, 0.69, 1), 0.003)
    ray(s, (0.301, 0.9), (0.405, 0.817), width=0.004)
    burst(s, (0.393, 0.7), 0.085, -28, 40)
    light(s, 7)


def structure(s, k, xy, width, view=(0.13, -1, 0.1), roll=0, depth=0):
    root = briefing.prop(s, k, view, roll, xy, width, depth)
    # Add panel seams to the solids, keeping navigation lamps clear.
    solids = [o for o in root.children if o.active_material.name.split(".")[0] not in stage.LAMPS]
    repaint(solids, {"Gold": ((1, 0.87, 0.68), 1, 1.2), "*": ((1, 0.91, 0.83), 0.47, 1.2)})
    hull_plates(solids, 0.38, 0.49)


def spire(k, x, z, r, h):
    """Octagonal communications mast with an illuminated docking collar."""
    k.lathe(
        "Steel",
        (x, 0, z),
        "z",
        [
            (h * a, r * b)
            for a, b in [
                (-0.5, 0.06),
                (-0.23, 0.24),
                (-0.08, 0.52),
                (0, 1),
                (0.06, 0.62),
                (0.14, 0.34),
                (0.5, 0.08),
            ]
        ],
        12,
        0.018,
        False,
    )
    for a, b in [
        (-0.32, 0.2),
        (-0.23, 0.32),
        (-0.13, 0.48),
        (-0.035, 0.92),
        (0.04, 0.91),
        (0.11, 0.52),
        (0.22, 0.34),
        (0.38, 0.21),
    ]:
        k.drum("Aluminium", (x, 0, z + a * h), b * r, 0.024 * h, bevel=0.018, count=12)
    k.drum("Frost", (x, 0, z + 0.01 * h), 0.95 * r, 0.009 * h, count=12)
    k.drum("Ruby", (x, 0, z + 0.51 * h), 0.08 * r, 0.022 * h)


def scaffold(k, start, end, z):
    for dz in (-0.16, 0.16):
        k.beam("Steel", (start, 0, z + dz), (end, 0, z + dz), 0.12, 0.1, 0.014)
    steps = round((end - start) * 1.8)
    for i in range(steps):
        x = start + (end - start) * i / steps
        offset = 0.16 * (-1) ** i
        k.beam("Aluminium", (x, 0, z + offset), (x + (end - start) / steps, 0, z - offset), 0.075, 0.075)


def drydock(s):
    sky(
        s,
        13,
        (0.15, 0.77, 0.36, 0.35, (0.35, 0.079, 0.41)),
        (0.37, 0.23, 0.28, 0.53, (0.43, 0.095, 0.42)),
        (0.83, 0.83, 0.4, 0.32, (0.088, 0.021, 0.25)),
        stars=0.8,
    )
    k = Kit(True)
    scaffold(k, -6, 6, 0)
    spire(k, 1.4, 0, 0.94, 6.2)
    k.beam("Nickel", (-3, 0, 0), (-1, 0, 2.6), 0.16, 0.15)
    k.beam("Nickel", (-1, 0, 2.6), (4, 0, 2.6), 0.16, 0.15)
    k.beam("Nickel", (4, 0, 2.6), (6, 0, 0), 0.16, 0.15)
    structure(s, k, (0.61, 0.675), 0.61, depth=75)
    for box, depth in [
        ((0.09, 0.47, 0.423, 0.733), 47),
        ((0.28, 0.575, 0.581, 0.83), 86),
        ((0.309, 0.107, 0.814, 0.613), 0),
        ((0.76, 0.325, 1.13, 0.636), 23),
    ]:
        hull(s, "orbital_shipyard", box, (1, -0.375, 0.265), -13, depth, (0.39, 0.35, 0.358), 0.08)
    light(s, 9, (1, 0.855, 0.84), (0.78, 0.54, 0.94))


def refinery(s):
    flare_cloud(s, 0.48, 0.55, 0.48)
    k = Kit(True)
    scaffold(k, 0, 12, 0)
    spire(k, 0, 2.5, 0.9, 6.1)
    for side in (-1, 1):
        k.beam("Nickel", (0, 0, 1.1), (side * 1.6, 0, 2.3), 0.19, 0.16)
        k.box("Aluminium", (side * 1.38, 0, 2.32), (0.76, 0.36, 0.18))
    for x in (0, 7):
        k.drum("Steel", (x, 0, 0), 1, 1.45, "y", 0.04, 12)
        k.ring("Aluminium", (x, -0.73, 0), 0.96, 0.79, 0.18, "y", 0.03, 12)
        k.drum("Nickel", (x, -0.82, 0), 0.46, 0.19, "y", 0.04, 8)
        for i in range(8):
            k.drum("White", (x + 0.59 * cos(i * pi / 4), -0.8, 0.59 * sin(i * pi / 4)), 0.052, 0.18, "y")
    k.drum("Nickel", (0, 0, 3.55), 1.28, 0.24, bevel=0.045)
    structure(s, k, (0.758, 0.388), 0.748, (0.04, -1, 0.22))
    hull(s, "bora_destroyer", (0.074, 0.225, 0.413, 0.431), (1, 0.24, 0.19), 8, 48)
    hull(s, "bora_destroyer", (0.443, 0.644, 0.815, 0.876), (1, 0.24, 0.19), -6, 43)
    k = Kit(True)
    scaffold(k, -2, 3, 0)
    k.drum("Steel", (0, 0, 0), 1, 1.5, "y", 0.045, 12)
    k.ring("Nickel", (0, -0.8, 0), 1, 0.69, 0.16, "y", 0.035, 12)
    k.drum("Aluminium", (0, -0.83, 0), 0.38, 0.16, "y", 0.021, 8)
    structure(s, k, (0.913, 0.758), 0.299, (0.25, -1, 0.15), 8, 24)
    light(s, 6.3, (1, 0.73, 0.48), (1, 0.7, 0.38))


def trident(s):
    sky(s, 23, stars=0.08)
    pair(s, 0.63, 0.43, 0.72)
    k = Kit(True)
    spire(k, 0, 0, 1.1, 10)
    for x, h in [(-4, 4.74), (1.2, 3.71), (4, 4.8)]:
        k.lathe("Steel", (x, 0, 0), "z", [(-0.3, 0.38), (0, 0.55), (0.6, 0.48), (h, 0.15)], 10, 0.025, False)
        for i in range(6):
            k.drum("Nickel", (x, 0, i * h / 6), 0.54 - 0.055 * i, 0.14, bevel=0.02)
        k.drum("Ruby", (x, 0, h), 0.13, 0.12)
        k.beam("Iron", (0, 0, -1.32), (x, 0, 0.02), 0.32, 0.38, 0.03)
    scaffold(k, -4, 4, 0.07)
    for side in (-1, 1):
        k.beam("Nickel", (0, 0, -1.74), (side * 2, 0, -3.64), 0.34, 0.4, 0.04)
        k.beam("Iron", (side * 2, 0, -3.64), (0, 0, -4.6), 0.34, 0.38, 0.04)
    structure(s, k, (0.443, 0.507), 0.403, (0.23, -1, 0.06))
    light(s, 3.6)


def outpost(s):
    sky(
        s,
        21,
        (0.17, 0.87, 0.68, 0.69, (0.066, 0.017, 0.29)),
        (0.55, 0.058, 0.67, 0.32, (0.09, 0.017, 0.28)),
        stars=1.3,
    )
    for x, y, w, d in [(0.215, 0.342, 0.17, 12), (0.501, 0.409, 0.077, 51)]:
        k = Kit(True)
        spire(k, 0, 0, 0.74, 5.2)
        k.drum("Aluminium", (0, 0, 0), 1.27, 0.1, bevel=0.024)
        structure(s, k, (x, y), w, depth=d)
    k = Kit(True)
    spire(k, 0, 0, 1.5, 12.33)
    for z, r in [(-2.5, 4.42), (-0.89, 3.59), (0.14, 2.7), (1.6, 2.25), (3.8, 2.56)]:
        k.lathe(
            "Aluminium",
            (0, 0, z),
            "z",
            [(-0.44, r * 0.4), (-0.13, r), (0.11, r), (0.43, r * 0.71)],
            16,
            0.025,
            False,
        )
        k.drum("Iron", (0, 0, z), r + 0.06, 0.121, count=16)
        for i in range(16):
            a = tau * i / 16
            k.box("Frost", (r * cos(a), r * sin(a), z), (0.13, 0.19, 0.062), yaw=a)
    for i in range(6):
        a = i * tau / 6
        k.lathe(
            "Aluminium",
            (1.58 * cos(a), 1.58 * sin(a), 2),
            "z",
            [(-0.6, 0.69), (0, 0.49), (1.1, 0.07)],
            8,
            0.025,
            False,
        )
    structure(s, k, (0.765, 0.508), 0.468, (0.29, -1, 0.025))
    light(s, 9, (1, 0.95, 0.91), (0.72, 0.53, 0.99))


def raid(s):
    sky(
        s,
        10,
        (0.11, 0.674, 0.51, 0.43, (0.086, 0.087, 0.185)),
        (0.48, 0.87, 0.39, 0.28, (0.071, 0.039, 0.121)),
        stars=0.12,
    )
    k = Kit(True)
    rng = Random(61)
    for x, y, w, h in [
        (-6, 1, 5, 4),
        (-1, 2, 4, 4.5),
        (3, 1, 3, 4.3),
        (6, 0.8, 3, 8),
        (5, -3, 5, 4.2),
        (-3, -4, 6, 2),
    ]:
        k.box("Iron", (x, y, h / 2), (w, 2.7, h), 0.086)
        for j in range(round(h * 2)):
            for i in range(round(w)):
                xx = x + i - w / 2 + 0.5
                k.box(
                    rng.choice(("Deck", "Steel", "Charcoal")),
                    (xx, y - 1.38, 0.24 + j * 0.5),
                    (0.94, 0.16, 0.46),
                    0.027,
                )
                if rng.random() < 0.22:
                    k.box("Pip", (xx, y - 1.47, 0.27 + j * 0.5), (0.098, 0.04, 0.04))
        for i in range(round(w)):
            for j in range(4):
                k.box("Frosted", (x + i - w / 2 + 0.5, y + j * 0.65 - 1, h), (0.94, 0.61, 0.08), 0.015)
        if h < 5:
            for i in range(round(w)):
                a = x - w / 2 + i
                for j in range(5):
                    k.box("Arcade", (a + 0.5, y - 1.51, h - j * 0.155), (0.96, 0.09, 0.13))
                k.beam("Steel", (a, y - 1.61, h), (a + 1, y - 1.61, h - 0.68), 0.08, 0.1)
                k.beam("Steel", (a, y - 1.61, h - 0.68), (a + 1, y - 1.61, h), 0.08, 0.1)
    structure(s, k, (0.461, 0.381), 1.18, (0.19, -1, 0.29))
    hull(s, "bora_station", (-0.21, -0.31, 0.58, 0.46), (-0.5, -1, 0.39), depth=-15)
    k = Kit(True)
    k.box("Iron", (0, 0, 0), (5, 0.85, 1.28), 0.08)
    for i in range(12):
        x = -2.25 + i * 0.407
        k.box("Nickel", (x, -0.45, 0), (0.39, 0.17, 1.13), 0.019)
        for j in range(4):
            k.box("Azure" if j == 2 else "Frosted", (x, -0.545, 0.41 - j * 0.23), (0.29, 0.04, 0.158))
    structure(s, k, (0.245, 0.137), 0.34, (0.36, -1, 0.22), -16, -33)
    hull(s, "battleaxe", (0.427, 0.845, 0.556, 0.929), (2, -4, 2), -18, 41)
    hull(s, "claymore", (0.017, 0.637, 0.163, 0.76), (1, -4, 2), 18, 26)
    for x in (0.39, 0.453):
        ray(s, (x, 0.752), (x + 0.037, 0.802), width=0.0014)
    burst(s, (0.294, 0.637), 0.38, -18, 6100)
    light(s, 4.7, (0.75, 0.78, 1))


def sortie(s):
    sky(s, 24, (0.585, 0.827, 0.082, 0.13, (0.015, 0.092, 0.034)), stars=0.12)
    world, _ = celestial.globe(s, 8, 0.918, 1.02, 0.33, 179, *briefing.OCHRE, bands=True)
    for node in world.active_material.node_tree.nodes:
        if node.type == "EMISSION":
            node.inputs[1].default_value = 1.3
    hull(s, "bora_destroyer", (-0.21, -0.16, 0.497, 0.385), (1, -0.84, 0.35), -12, 42, (0.23, 0.115, 0.053))
    k = Kit(True)
    spire(k, 0, 0, 0.71, 5)
    scaffold(k, -4, 4, 1)
    for sign in (-1, 1):
        k.beam("Steel", (0, 0, -0.39), (sign * 2, 0, -2.08), 0.44, 0.36, 0.04)
    structure(s, k, (0.269, 0.51), 0.395, depth=32)
    ships = fleet("battleaxe")
    engines(ships[0], 7.8, 0.44, (0.43, 1, 0.1))
    for xy, width, d, angle in [((0.703, 0.406), 0.71, -18, 34), ((0.711, 0.698), 0.131, 36, -43)]:
        instance(s, ships, xy, width, d, (-0.21, 1, 0.45), angle)
    for x, y in [(0.57, 0.866), (0.648, 0.823)]:
        burst(s, (x, y), 0.038, 15, 16, True)
    light(s, 5.7, (1, 0.77, 0.51), (0.61, 0.72, 0.47))


def approach(s):
    bg = Sky(s, 22)
    bg.cloud((0.611, 0.29, 0.56, 0.54, -34), "006877", 1.6, 2.6, ragged=0.36)
    for ry, c, p in [(0.254, "ba4416", 1.5), (0.135, "ffb439", 3), (0.065, "fffad9", 5)]:
        bg.cloud((0.644, 0.64, 0.68, ry, -29), c, p, 3.3, ragged=0.27)
    bg.stars(25, 0.052, 0.42, 1.56)
    bg.finish("44485a", 0.8)
    k = Kit(True)
    k.drum("Iron", (0, 0, 0), 1, 10, bevel=0.055)
    for z, r in [(-3.23, 3.44), (-1.03, 3.31), (0.77, 4.52), (2.32, 3.78), (4.33, 2.03)]:
        k.drum("Steel", (0, 0, z), r, 0.8, bevel=0.06, count=12)
        k.drum("Nickel", (0, 0, z + 0.26), r + 0.08, 0.12, count=12)
        for i in range(24):
            a = tau * i / 24
            k.box(
                "Aluminium", (r * 0.812 * cos(a), r * 0.812 * sin(a), z - 0.53), (0.64, 0.42, 0.27), 0.027, a
            )
            k.box("Pip", (r * 0.933 * cos(a), r * 0.933 * sin(a), z - 0.61), (0.1, 0.16, 0.09), yaw=a)
    for z in (-2.1, -0.094, 1.62, 3.29):
        for x in (-1.74, -1.16, 1.16, 1.74):
            k.box("Steel", (x, -1, z), (0.53, 0.92, 1.17), 0.05)
            k.box("Pip", (x, -1.48, z), (0.32, 0.06, 0.1))
    k.box("Steel", (-3, 0, 0.84), (6, 0.84, 0.58), 0.04)
    structure(s, k, (0.923, 0.51), 0.872, (0.13, -1, 0.064), depth=-1)
    for x, y, w, d in [(0.196, 0.631, 0.192, 65), (0.382, 0.438, 0.249, 26), (0.33, 0.245, 0.205, 51)]:
        hull(
            s,
            "galspan_miner",
            (x - w / 2, y - 0.09, x + w / 2, y + 0.09),
            (1, 0.55, 0.51),
            23,
            d,
            jet=(6, 0.59),
        )
    light(s, 6.8, (0.83, 0.89, 1))


def tours(s):
    bg = Sky(s, 20)
    bg.cloud((0.19, 0.787, 0.57, 0.26, 31), "99879d", 1.2, 4.1)
    bg.veil((0.23, 0.827, 0.5, 0.049, 31), "090511", 1.6, 4.1, ragged=0.18)
    bg.stars(84, 0.085, 0.74, 3.6)
    bg.stars(27, 0.062, 0.83, 5.4)
    bg.finish("737887", 0.8)
    k = Kit(True)

    # Broad glazed observation deck above an asymmetric tapering gold keel.
    def deck(m, z0, z1, l0, l1, r0, r1, w0, w1):
        k.loft(
            m,
            [
                [(left, -w, z), (r, -w, z), (r, w, z), (left, w, z)]
                for z, left, r, w in [(z0, l0, r0, w0), (z1, l1, r1, w1)]
            ],
            0.046,
        )

    deck("Gold", -4.1, 1.31, -3.1, -4.6, -2.96, 5.91, 0.16, 2.42)
    deck("Steel", 1.31, 3.35, -4.6, -6, 5.13, 6.24, 2.42, 2.79)
    deck("Gold", 3.33, 3.52, -6, -6, 6.22, 6.31, 2.8, 2.8)
    deck("Aluminium", 3.52, 4.68, -6, -6.36, 6.31, 6.62, 2.79, 2.41)
    for i in range(23):
        x = -5.76 + i * 0.54
        k.box("Frosted", (x, -2.62, 4.09), (0.494, 0.33, 1.04), 0.03)
        if -4.35 < x < 5:
            k.box("Nickel", (x, -2.65, 2.42), (0.49, 0.11, 1.02), 0.028)
            for j in range(3):
                k.box("Pip", (x, -2.73, 2.12 + j * 0.26), (0.32, 0.04, 0.094))
    for i in range(11):
        a = i / 11
        k.box("Nickel", (0.65 - 3.68 * a, -2.42 + 2.26 * a, 1.22 - 5.41 * a), (10.7 * (1 - a), 0.12, 0.092))
    k.drum("Steel", (3.55, 0, 5.27), 0.067, 1.79)
    k.drum("Nickel", (3.55, 0, 5.73), 0.59, 0.08)
    structure(s, k, (0.426, 0.476), 0.791, (-0.71, -1, 0.061), -5)
    light(s, 9.7)
    # The tourism mark sits in screen space in front of the star field.
    loc, span = celestial.plane(s, 0.766, 0.099, -41)
    font = bpy.data.curves.new("Wordmark", "FONT")
    font.body = "Nebula Tours"
    font.align_x = "CENTER"
    font.space_character = 1.34
    font.size = span * 0.051
    text = stage.item("Tour operator", font, s.collection)
    text.location = loc
    text.rotation_euler.x = pi / 2
    font.materials.append(paint("Lettering", (0.58, 0.75, 1), 0, 1.2))
    for off, shade in [(0, (0.015, 0.21, 1)), (0.013, (0.44, 0.8, 1))]:
        path = bpy.data.curves.new("Swoosh", "CURVE")
        path.dimensions = "3D"
        path.bevel_depth = span * 0.008
        spline = path.splines.new("BEZIER")
        points = [(0.637, 0.204, 0.02), (0.715, 0.332, 1), (0.762, 0.218, 0.87), (0.894, 0.283, 0.02)]
        spline.bezier_points.add(len(points) - 1)
        for point, (x, y, r) in zip(spline.bezier_points, points):
            point.co = celestial.plane(s, x + off, y + off, -41)[0]
            point.handle_left_type = point.handle_right_type = "AUTO"
            point.radius = r
        path.materials.append(paint("Orbit", shade, 0, 2))
        stage.item("Orbit", path, s.collection)


SCENES = {
    "JOBB10T": raid,
    "JOBB13T": drydock,
    "JOBB18T": refinery,
    "JOBB24T": sortie,
    "JOBB31T": wing,
    "JOBFR26T": lambda s: transit(s, "JOBDI09T"),
    "JOBG16T": flagship,
    "JOBG22T": approach,
    "JOBG23T": trident,
    "JOBG26T": cruiser,
    "JOBG32T": crossfire,
    "JOBGC51B": pursuit,
    "JOBI20T": tours,
    "JOBI21T": outpost,
    "JOBMYS8T": mystery,
    "JOBMYS9T": lambda s: pass_gate(s, 8),
}


def render(stem, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    stage.settings(s, 384 if draft else 3840, 4 if draft else 64, "OPTIX")
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising = True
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
                str(OUTPUT / path.name.lower()),
            ],
            check=True,
        )


if __name__ == "__main__":
    if bpy.app.version != (3, 3, 1) or not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use Blender 3.3.1 in background mode with --factory-startup")
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="+", choices=["all", *SCENES])
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for name in SCENES if "all" in args.names else args.names:
        render(name, args.draft)

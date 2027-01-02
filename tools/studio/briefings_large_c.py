"""Final wide board plates, built entirely from studio assets and procedural geometry.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/briefings_large_c.py
Append -- [STEM ...] [--proof] to select scenes or render private proofs.
Host Python with Pillow reduces the private 3840x2415 frames to 1280x805.
"""

import argparse
from math import cos, pi, radians, sin, tau
from pathlib import Path
import subprocess
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
# ruff: noqa: E402
from tools.studio import briefing, celestial, stage
from tools.studio.briefings_faithful_a import sun
from tools.studio.briefings_large import flare, flight, ship, world
from tools.studio.briefings_small_a import light, structure
from tools.studio.briefings_story import sky
from tools.studio.parts import Kit
from tools.studio.scrub import strip_png_text

WORK = ROOT / ".local/briefing-review/large_c"
OUTPUT = briefing.STUDIES / "briefings_large_c/r01"
BLACK = (0, 0, 0)
WHITE = (1.8, 1.8, 1.8)


def ink(rgb, additive=False):
    mat = bpy.data.materials.new("Phosphor")
    g = celestial.Shader(mat)
    emission = g.glow((*rgb, 1))
    if additive:
        add = g.node("AddShader")
        g.wire(add.inputs[0], g.node("BsdfTransparent").outputs[0])
        g.wire(add.inputs[1], emission)
        emission = add.outputs[0]
    g.wire(g.node("OutputMaterial").inputs[0], emission)
    return mat


def overlay(s, points, material, depth, faces=None):
    """Vector artwork in aperture pixels, origin at the upper left."""
    mesh = bpy.data.meshes.new("Display")
    vertices = [celestial.plane(s, x / 256, 1 - y / 161, depth)[0] for x, y in points]
    mesh.from_pydata(vertices, [], faces or [list(range(len(points)))])
    mesh.materials.append(material)
    obj = stage.item("Display", mesh, s.collection)
    obj.visible_shadow = False
    return obj


def arc(s, mat, center, radius, width, depth, start=0, sweep=360, squeeze=1, tilt=0):
    points = []
    angle = radians(tilt)
    for i in range(161):
        t = radians(start + i * sweep / 160)
        for r in (radius - width / 2, radius + width / 2):
            x, y = r * cos(t), r * sin(t) * squeeze
            points.append(
                (
                    center[0] + x * cos(angle) - y * sin(angle),
                    center[1] + x * sin(angle) + y * cos(angle),
                )
            )
    overlay(s, points, mat, depth, [(i, i + 1, i + 3, i + 2) for i in range(0, 320, 2)])


def caption(s, text, x, y, w, h, color, spacing=1.24, weight=0, slant=0):
    font = bpy.data.curves.new(text, "FONT")
    font.body = text
    font.space_character = spacing
    font.offset = weight
    font.shear = slant
    font.materials.append(ink(color))
    obj = stage.item(text, font, s.collection)
    obj.rotation_euler.x = pi / 2
    bpy.context.view_layer.update()
    pos, span = celestial.plane(s, x / 256, 1 - y / 161, -45)
    for axis, size, world_axis in ((0, w, 0), (1, h, 2)):
        coords = [p[axis] for p in obj.bound_box]
        obj.scale[axis] = span * size / (256 * (max(coords) - min(coords)))
        pos[world_axis] -= obj.scale[axis] * (min(coords) + max(coords)) / 2
    obj.location = pos


def display(s):
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0
    sky(s, 0, base=BLACK, stars=0)
    glow = next(n for n in s.node_tree.nodes if n.type == "GLARE")
    glow.threshold = 0.45
    glow.mix = -0.71
    glow.size = 8


def arena(s, event):
    display(s)
    metal = bpy.data.materials.new("Brushed tournament insignia")
    g = celestial.Shader(metal)
    uv = g.node("TexCoord").outputs["Window"]
    grain = g.noise(uv, 46, 6, 0.69)
    lightness = g.op("ADD", g.noise(uv, 2, 2, 0.4), g.op("MULTIPLY", grain, 0.46))
    steel = g.ramp(
        lightness,
        [
            (0.54, (0.009, 0.013, 0.025)),
            (0.75, (0.07, 0.11, 0.17)),
            (0.94, (0.53, 0.66, 0.83)),
        ],
    )
    g.wire(g.node("OutputMaterial").inputs[0], g.glow(steel))
    arc(s, metal, (132, 80), 86, 8, 2, squeeze=0.697, tilt=32)
    overlay(
        s,
        [
            (103, 15),
            (139, 71),
            (77, 118),
            (147, 83),
            (195, 135),
            (158, 74),
            (180, 42),
            (145, 57),
        ],
        metal,
        1,
    )
    overlay(s, [(104, 17), (149, 76), (193, 132), (151, 79)], ink((0.003, 0.006, 0.011)), 0)
    for x in range(32, 239, 19):
        flare(s, x / 256, 1 - 65 / 161, 0.45, 0.164, 0, (0.001, 0.012, 0.32), -12)
    flare(s, 0.51, 1 - 65 / 161, 0.69, 0.2, 0, (0.06, 0.55, 0.76), -15)
    caption(s, "THE FENRIS", 131, 46, 118, 7, (0.82, 0.82, 0.77), 1.82)
    caption(s, "ARENA", 127, 65, 227, 16, WHITE, 1.26, 0.027)
    for x in (14, 42, 64, 86, 110, 128, 148, 180, 201, 229):
        for y in [57, 71] if x in (64, 110, 128, 148, 180) else [71]:
            overlay(
                s,
                [(x, y), (x + 11, y), (x + 11, y + 1.9), (x, y + 1.9)],
                ink(WHITE),
                -46,
            )
    red = (1.1, 0.001, 0.024)
    gold = (1.6, 1.22, 0.003)
    if event == "tier":
        caption(s, "TIER", 127, 94, 44, 15, red, 1.49)
        arc(s, ink(red), (127, 119), 13, 1.7, -32)
        caption(s, "5", 127, 119, 6, 14, red)
    elif event == "champion":
        caption(s, "GRAND ARENA", 127, 95, 210, 19, gold, 1.53, .011)
        caption(s, "CHAMPION", 129, 120, 131, 19, gold, 1.46, .011)
    else:
        caption(s, "BONUS ROUND", 127, 94, 142, 15, red, 1.53)


# Flight recorder feeds share the same three-segment targeting reticle.
FEEDS = {
    "JOBMYS08": (
        "T/F-006-002",
        (1, 0.94, 0.83),
        (
            (0.05, 0.69, 0.32, 0.45, (0.053, 0.16, 0.46)),
            (0.68, 0.68, 0.41, 0.22, (0.31, 0.044, 0.39)),
            (0.86, 0.37, 0.32, 0.38, (0.042, 0.12, 0.5)),
        ),
    ),
    "JOBMYS09": (
        "T/R-006-008",
        (1, 0.67, 0.48),
        (
            (0.32, 0.89, 0.6, 0.84, (0.31, 0.002, 0.002)),
            (0.44, 0.16, 0.54, 0.41, (0.18, 0.036, 0.14)),
            (0.79, 0.14, 0.74, 0.64, (0.92, 0.046, 0.014)),
        ),
    ),
    "JOBNEU24": (
        "H/B-003-003",
        (1, 0.74, 0.4),
        (
            (0.27, 0.42, 0.48, 0.41, (0.12, 0.36, 0.55)),
            (0.52, 0.98, 0.46, 0.58, (0.12, 0.13, 0.42)),
            (0.72, 0.39, 0.32, 0.43, (0.08, 0.23, 0.31)),
        ),
    ),
    "JOBNEU25": (
        "H/F-006-001",
        (0.76, 0.87, 1),
        (
            (0.67, 0.81, 0.6, 0.8, (0.065, 0.14, 0.5)),
            (0.74, 0.23, 0.4, 0.62, (0.21, 0.024, 0.11)),
            (0.29, 0.32, 0.58, 0.47, (0.014, 0.032, 0.23)),
        ),
    ),
    "JOBNEU26": (
        "H/G-008-001",
        (1, 0.89, 0.62),
        (
            (0.18, 0.89, 0.56, 0.58, (1.44, 0.34, 0.053)),
            (0.63, 0.66, 0.5, 0.65, (0.38, 0.19, 0.039)),
            (0.57, 0.34, 0.78, 0.69, (0.036, 0.26, 0.16)),
        ),
    ),
}


def recorder(s, stem):
    display(s)
    label, tone, fields = FEEDS[stem]
    sky(
        s,
        64 + list(FEEDS).index(stem),
        *((x, y, rx, ry, tuple(0.65 * c for c in rgb)) for x, y, rx, ry, rgb in fields),
        stars=0.12,
    )
    if stem == "JOBMYS09":
        flare(s, 0.73, 0.34, 2.2, 1.8, 0, (0.27, 0.006, 0.001), 1)
    if stem == "JOBMYS08":
        flare(s, .48, .51, 1.73, .074, -32, (.32, .45, 1.27), 2)
        for r, color in [(108, (0.042, 0.095, 0.31)), (84, (0.074, 0.011, 0.15))]:
            for i in range(7):
                arc(
                    s,
                    ink(tuple(c * 0.15 for c in color), True),
                    (116, 93),
                    r,
                    50 - i * 7,
                    4 + r / 100 + i * 0.02,
                    0,
                    360,
                    0.46,
                    28,
                )
    if stem == "JOBNEU25":
        flare(s, 0.56, 0.51, 0.94, 0.89, 0, (0.03, 0.29, 1.3), 0)
    for i, (spread, power) in enumerate(((21, 0.026), (12, 0.053), (6, 0.095), (2.3, 0.39))):
        mat = ink(tuple(c * power for c in tone), True)
        arc(s, mat, (128, 93), 51, spread, -10 - i)
        for start in (-112, -4, 136):
            for j in range(4):
                arc(s, mat, (128, 93), 58 + j * 3, spread, -20 - i - j * 0.12, start, 47)
    caption(s, label, 58, 8, 111, 10, tone, 1.56, slant=0.13)
    scan = bpy.data.materials.new("Raster")
    g = celestial.Shader(scan)
    transparent = g.node("BsdfTransparent")
    transparent.inputs[0].default_value = (0.55, 0.55, 0.55, 1)
    g.wire(g.node("OutputMaterial").inputs[0], transparent.outputs[0])
    points = [(x, y + dy) for y in range(0, 162, 2) for x, dy in ((0, 0), (256, 0), (256, 0.69), (0, 0.69))]
    overlay(s, points, scan, -48, [tuple(range(i, i + 4)) for i in range(0, len(points), 4)])


def hiring(s):
    display(s)
    dim = ink((0.023, 0.022, 0.023))

    def bar(x, y, w, h, mat, z):
        overlay(s, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], mat, z)

    for i in range(13):
        bar(22 + i * 18, 20, 0.36, 109, dim, 10)
    for i in range(6):
        bar(8, 35 + i * 18, 240, 0.39, dim, 11)
    for x in [8, 247]:
        bar(x, 16, 0.6, 126, dim, 9)
        for y in [16, 142]:
            bar(x, y, 4 if x == 8 else -4, 0.6, dim, 8)
    for i in range(24):
        for y in [147, 152]:
            bar(35 + i * 8.6, y, 0.8, 3, dim, 8)
    arc(s, ink((0.26, 0.014, 0)), (128, 76), 103, 19, 2, squeeze=0.34)
    for x in [16, 43, 73, 101, 155, 183, 213, 240]:
        flare(s, x / 256, 0.53, 0.115, 0.86, 0, (0.78, 0.08, 0.001), -12)
    for x in [48, 208, 128]:
        flare(s, x / 256, 0.53, 0.72, 0.66, 0, (0.23, 0.009, 0), -21)
    caption(s, "DISPLAY MODE", 51, 7, 92, 8, (0.054,) * 3, 1.58, slant=0.12)
    gold = (1.5, 1.13, 0.002)
    caption(s, "NEW", 133, 59, 43, 11, gold, weight=0.012)
    caption(s, "WINGMAN NOW AVAILABLE", 129, 77, 210, 9, gold, weight=.009)
    caption(s, "FOR HIRE.", 130, 93, 80, 8, gold, weight=0.003)
    caption(s, "Subject to availability.", 131, 132, 84, 7, (.16, 1.23, .029), weight=.012)
    caption(
        s,
        "Consult regional job boards for terms of agreement.",
        129,
        141,
        193,
        7,
        (.16, 1.23, .029),
        weight=.012,
    )


def array(s):
    sky(
        s,
        96,
        (0.19, 0.52, 0.28, 0.61, (0.014, 0.16, 0.063)),
        (0.52, 0.15, 0.47, 0.32, (0.014, 0.158, 0.116)),
        (0.84, 0.6, 0.29, 0.46, (0.18, 0.12, 0.018)),
        (0.92, 0.56, 0.22, 0.29, (0.013, 0.135, 0.068)),
        stars=0.32,
    )
    k = Kit(True)
    for x in range(-3, 4):
        for y in range(-3, 4):
            k.box("Nickel", (x, y, 0), (0.987, 0.987, 0.28), 0.025)
            k.box("Steel", (x, y, 0.15), (0.89, 0.89, 0.05), 0.016)
    structure(s, k, (0.559, 0.39), 0.54, (8, -9, 13), 1, 19)
    ship(
        s,
        "singularity_array",
        0.508,
        0.573,
        0.466,
        (7, -14, 9),
        -8,
        (0.68, 0.76, 0.9),
        scale=(1, 1, 1.16),
    )
    light(s, 7)
    sun(s, "Apron bounce", (1, -3, -2), 4.9, (0.7, 0.78, 1))


def transport(s, upper):
    if upper:
        sky(
            s,
            72,
            (0.48, 0.47, 0.52, 0.58, (0.036, 0.137, 0.13)),
            (0.65, 0.78, 0.43, 0.32, (0.12, 0.063, 0.012)),
            stars=1.23,
        )
    else:
        sky(
            s,
            53,
            (0.48, 0.57, 0.55, 0.63, (0.047, 0.057, 0.158)),
            (0.37, 0.27, 0.33, 0.35, (0.086, 0.052, 0.03)),
            stars=1.25,
        )
    k = Kit(True)
    k.shell(
        "Iron",
        [
            (-7, 1.56, -1, 1),
            (-5, 1.88, -1.24, 1.24),
            (6.2, 1.88, -1.24, 1.24),
            (7.2, 1.58, -1, 1),
        ],
        0.06,
    )
    for i in range(3):
        y = i * 3.76 - 3.8
        k.shell(
            "Steel",
            [
                (y + d, w, -h, h)
                for d, w, h in [
                    (-1.78, 1.88, 1.36),
                    (-1.4, 2.08, 1.58),
                    (1.22, 2.08, 1.58),
                    (1.65, 1.87, 1.31),
                ]
            ],
            0.034,
        )
        for side in (-1, 1):
            for z in (-1, 1):
                k.box("Deck", (side * 0.76, y, z * 1.53), (1.11, 2.66, 0.24), 0.05)
                k.box(
                    "Nickel",
                    (side * 0.76, y + 0.67, z * 1.67),
                    (1.03, 0.98, 0.092),
                    0.02,
                )
                k.beam(
                    "Aluminium",
                    (side * 1.49, y, z * 1.01),
                    (side * 3.14, y + 0.15, z * 2.82),
                    .83 if upper else 1.31,
                    .34 if upper else .53,
                    0.05,
                )
                k.beam(
                    "Steel",
                    (side * 1.66, y - 0.22, z * 1.01),
                    (side * 3.02, y - 0.08, z * 2.87),
                    0.37,
                    .38 if upper else .61,
                    0.024,
                )
                for j in range(4):
                    k.box(
                        "Iron",
                        (side * (1.8 + 0.16 * j), y + 0.11, z * (1.58 + 0.203 * j)),
                        (0.18, 0.44, 0.2),
                    )
            k.box("Charcoal", (side * 2.07, y, 0), (0.39, 2.14, 1.94), 0.09)
            for z in (-0.88, 0.88):
                k.box("Nickel", (side * 2.22, y, z), (0.22, 2.19, 0.19), 0.023)
            for j in range(5):
                k.box(
                    "Steel",
                    (side * 2.29, y, 0.26 * j - 0.48),
                    (0.24, 1.71, 0.13),
                    0.021,
                )
            for dz in (-1.25, 1.25):
                k.box(
                    "Aluminium",
                    (side * 1.93, y + 1.42, dz * 0.51),
                    (0.46, 0.45, 1.04),
                    0.053,
                )
        for j in range(8):
            for z in (-1, 1):
                k.box("Iron", (0, y - 0.9 + j * 0.28, 1.6 * z), (0.36, 0.16, 0.12), 0.014)
    for z in (-1, 1):
        k.shell(
            "Deck",
            [
                (y, w, z * h - 0.23, z * h + 0.23)
                for y, w, h in [
                    (-8.61, 1.47, 0.85),
                    (-7.52, 1.91, 1.27),
                    (-5.48, 1.91, 1.28),
                ]
            ],
            0.047,
        )
        for side in (-1, 1):
            k.beam(
                "Nickel",
                (side * 1.83, -6.44, z * 1.13),
                (side * 1.62, -8.9, z * 0.52),
                0.21,
                0.27,
                0.024,
            )
            k.box("Deck", (side * 1, 6.81, z * 0.93), (1.61, 2.79, 0.41), 0.03)
    for side in (-1, 1):
        k.drum("Iron", (side * 0.82, -7.05, 0), 0.71, 0.41, "y", 0.035, 12)
        k.ring("Nickel", (side * 0.82, -7.24, 0), 0.64, 0.49, 0.24, "y", 0.016, 12)
    if upper:
        structure(s, k, (0.487, 0.493), 0.735, (-13, -15, 9), 4)
        light(s, 7.2, (0.91, 0.95, 1), (0.72, 0.84, 1))
    else:
        structure(s, k, (0.506, 0.48), 0.849, (15, -9, -6), 8)
        light(s, 5.3, (0.74, 0.86, 1))
        sun(s, "Hull bounce", (-2, 1, -3), 3.3, (0.53, 0.68, 1))


def dome(k, x, y, z, r, mat):
    """Low triangulated glass roof over a circular service collar."""
    k.drum("Iron", (x, y, z), r * 1.04, r * 0.26, bevel=0.03, count=12)
    k.drum("Nickel", (x, y, z + r * 0.14), r * 1.02, r * 0.07, count=12)
    for i in range(12):

        def point(n, radius, h):
            a = n * tau / 12
            return (x + r * radius * cos(a), y + r * radius * sin(a), z + r * h)

        a, b = point(i, 1, 0.18), point(i + 1, 1, 0.18)
        c, d = point(i + 1.5, 0.57, 0.47), point(i + 0.5, 0.57, 0.47)
        top = point(0, 0, 0.56)
        k.raw(mat, [a, b, c, d, top], [(0, 1, 3), (1, 2, 3), (3, 2, 4)])
        for u, v in [(a, b), (a, d), (b, d), (c, d), (d, top)]:
            k.beam("Iron", u, v, r * 0.038, r * 0.038)


def gaia(s):
    sky(s, 94, stars=0.48)
    world(
        s,
        27,
        0.102,
        0.945,
        0.28,
        163,
        (0.22, 0.042, 0.038),
        (0.43, 0.18, 0.128),
        (1, 0.74, 0.68),
        (0.65, 0.23, 0.19),
    )
    world(s, 44, 0.081, 0.63, 0.081, 117, *briefing.OCHRE)
    k = Kit(True)
    dome(k, 0, 0, 0.57, 1.57, "Frosted")
    k.drum("Deck", (0, 0, -0.54), 1.98, 1.93, count=12)
    for i in range(8):
        a = i * pi / 4 - 0.22

        def block(mat, x, y, z, w, d, h):
            k.box(
                mat,
                (x * cos(a) - y * sin(a), x * sin(a) + y * cos(a), z),
                (w, d, h),
                0.036,
                a,
            )

        if i == 3:
            block("Deck", 4.45, 0, 0, 5.64, 2.25, 1.42)
            for j in range(4):
                block("Ivory", 2.55 + 1.31 * j, 0, 0.78, 1.19, 2.17, 0.088)
            continue
        block("Steel", 3.5, 0, 0, 4, 0.54, 0.55)
        block("Nickel", 4.74, 0, 0, 1.19, 1.21, 1.21)
        for j in range(4):
            block("Iron", 2.11 + 0.44 * j, 0, 0, 0.12, 0.65, 0.66)
        block("Deck", 6.16, 0, 0, 2.6, 1.47, 1.48)
        for sign in (-1, 1):
            block("Ivory", 6.35, 0, sign * 0.72, 2.21, 1.36, 0.25)
            block("Ivory", 6.35, sign * 0.74, 0, 2.21, 0.12, 1.17)
            block("Frosted", 6.35, 0, sign * 0.86, 2.33, 1.32, 0.06)
            for j in range(4):
                block("Iron", 5.25 + j * 0.72, 0, sign * 0.91, 0.068, 1.38, 0.06)
            block("Iron", 6.31, 0, sign * 0.91, 2.3, 0.057, 0.06)
    structure(s, k, (0.579, 0.255), 1.19, (5, -12, 10), -27)
    light(s, 10, (1, 0.8, 0.59), (0.56, 0.65, 1))


def brighten_worlds(s, intensity):
    for obj in s.objects:
        if obj.name.startswith("World "):
            for node in obj.active_material.node_tree.nodes:
                if node.type == "EMISSION":
                    node.inputs[1].default_value = intensity


def void(s):
    sky(s, 123, stars=0.39)
    world(
        s,
        45,
        0.16,
        0.967,
        0.378,
        191,
        (0.059, 0.063, 0.067),
        (0.164, 0.164, 0.179),
        (0.42, 0.45, 0.43),
        (0.15, 0.16, 0.18),
    )
    world(
        s,
        23,
        0.511,
        0.841,
        0.078,
        124,
        (0.03, 0.043, 0.052),
        (0.103, 0.088, 0.16),
        (0.38, 0.33, 0.39),
        (0.22, 0.13, 0.22),
    )
    k = Kit(True)
    for y in (-4, 4):
        k.drum("Deck", (0, y, 0), 1.34, 7.8, "x", 0.035, 10)
        k.box("Iron", (0, y, -1.35), (7.82, 1.13, 0.67), 0.044)
        for x in (-3.8, -1.51, 0, 1.51, 3.8):
            k.ring("Nickel", (x, y, 0), 1.54, 1.25, 0.41, "x", 0.038, 10)
            for j in range(10):
                a = j * tau / 10
                k.box("Pip", (x, y + 1.5 * cos(a), 1.5 * sin(a)), (0.12, 0.14, 0.1))
        for x in (-2.9, 2.9):
            for sign in (-1, 1):
                k.box("Steel", (x, y, sign * 2.88), (0.43, 0.77, 4.6), 0.04)
                k.box("Deck", (x, y, sign * 4.95), (0.87, 2.56, 0.47), 0.058)
                k.beam(
                    "Nickel",
                    (x, y, sign * 3.41),
                    (x, y + 1.19, sign * 4.97),
                    0.28,
                    0.37,
                )
                for j in range(6):
                    k.box(
                        "Iron",
                        (x, y, sign * (1.7 + 0.56 * j)),
                        (0.54, 0.92, 0.13),
                        0.017,
                    )
    for x in (-2.9, 2.9):
        k.box("Iron", (x, 0, 0), (0.73, 7, 0.71))
        for sign in (-1, 1):
            k.box("Deck", (x, 0, sign * 4.93), (0.37, 7.5, 0.32))
    structure(s, k, (0.778, 0.233), 0.763, (-14, -9, 5), 2)
    ship(
        s,
        "orbital_shipyard",
        0.812,
        0.323,
        0.55,
        (-12, -9, 4),
        -3,
        (0.49, 0.41, 0.4),
        depth=43,
    )
    light(s, 4.8, (1, 0.76, 0.69), (0.48, 0.58, 0.86))


def landing(s):
    sky(s, 237, stars=2.4)
    world(
        s,
        62,
        0.456,
        0.725,
        0.402,
        191,
        (0.085, 0.21, 0.49),
        (0.13, 0.27, 0.46),
        (0.33, 0.41, 0.57),
        (0.24, 0.53, 0.91),
    )
    world(s, 37, 0.754, 0.374, 0.104, 128, *briefing.OCHRE)
    ship(
        s,
        "galspan_station",
        0.782,
        0.745,
        0.889,
        (6, -16, 4),
        1,
        (0.41, 0.46, 0.56),
        depth=49,
    )
    k = Kit(True)
    dome(k, 0, 0, 0, 2.6, "White")
    structure(s, k, (0.917, 0.838), 0.401, (2, -13, 5), 0, 16)
    k = Kit(True)
    k.shell("Iron", [(-4, 5, -1.69, 0), (4, 5, -1.69, 0)], 0.06, 0.14)
    k.box("Charcoal", (0, 0, 0.07), (5.81, 6.3, 0.17), 0.03)
    k.box("Deck", (0, 0, 0.17), (5.51, 5.92, 0.12), 0.014)
    for x in (-1, 1):
        for y in (-1, 1):
            k.box("Glow teal", (1.38 * x, y * 1.17, 0.24), (0.11, 0.91, 0.03))
            k.box("Glow teal", (1.03 * x, y * 1.57, 0.24), (0.79, 0.13, 0.03))
        for j in range(7):
            k.box("Iron", (x * (3.12 + j * 0.2), 0, 0.05), (0.1, 0.92, 0.12))
            k.box("Pip", (x * (3.12 + j * 0.2), 0.5, 0.053), (0.063, 0.21, 0.07))
    k.box("Steel", (0, -6, -0.87), (1.61, 4.6, 0.9), 0.05)
    for i in range(9):
        k.box("Iron", (0, -4.1 - i * 0.49, -0.87), (1.72, 0.11, 1.04), 0.023)
    for sign in (-1, 1):
        k.box("Charcoal", (sign * 3, -4, -0.81), (2.57, 0.58, 1.28), 0.09)
        k.box("Steel", (sign * 3, -4.28, -0.82), (2.38, 0.14, 1.09), 0.05)
        k.box("Nickel", (sign * 0.61, -6, -0.28), (0.13, 4.6, 0.16), 0.04)
    structure(s, k, (0.39, 0.211), 0.766, (7, -13, 5), 0, -14)
    light(s, 4.9, (0.68, 0.81, 1), (0.52, 0.66, 1))


def pilot(s):
    """Open helmet in the comm studio's 896-unit sculpting coordinates."""
    from tools.studio.comm_kit import Eye, eyebrow, flesh, suit
    from tools.studio.relief import Rig, Sheet, bump, ellipsoid, plane
    import numpy as np

    rig = Rig(s, -0.67)
    s.camera.data.lens *= 896 / 1140
    s.camera.data.dof.use_dof = False
    sky(
        s,
        36,
        (0.35, 0.85, 0.53, 0.58, (0.36, 0.049, 0.169)),
        (0.65, 0.66, 0.49, 0.38, (0.13, 0.019, 0.063)),
        stars=0.36,
    )
    for left, right, c in [
        (0, 40, (0.009, 0.019, 0.031)),
        (5, 16, (0.043, 0.067, 0.071)),
        (19, 22, (0.024, 0.043, 0.054)),
    ]:
        overlay(
            s,
            [(left, 0), (right, 0), (right, 161), (left, 161)],
            ink(c),
            14 - left / 10,
        )

    steel = (0.14, 0.17, 0.19)
    rubber = (0.018, 0.013, 0.022)
    skin = (0.329, 0.097, 0.027)
    suit(
        rig,
        [
            (42, 861),
            (135, 679),
            (248, 605),
            (469, 561),
            (667, 604),
            (783, 678),
            (873, 861),
        ],
        ellipsoid(464, 818, 514, 281, 151, -97),
        steel,
        49,
        lines=[
            [(130, 903), (224, 736), (337, 635)],
            [(764, 891), (699, 738), (591, 623)],
        ],
    )
    suit(
        rig,
        [(293, 658), (346, 543), (593, 543), (636, 660), (468, 765)],
        ellipsoid(463, 671, 212, 168, 88, 2),
        skin,
        12,
        folds=1,
        bevel=6,
    )
    for sign in (-1, 1):

        def side(points):
            return [(465 + sign * x, y) for x, y in points]

        strap = Sheet(
            side([(104, 567), (185, 577), (259, 701), (210, 716), (115, 643)]),
            plane(102),
            9,
        )
        strap.coat((0.13, 0.028, 0.029), 0.31)
        strap.coat(
            steel,
            0.6,
            0.32,
            strap.lift(side([(127, 632), (231, 654), (248, 686), (200, 686)]), 8),
        )
        strap.age(49)
        rig.add(strap, "Buckle")
    collar = Sheet(
        [(294, 488), (621, 493), (599, 616), (465, 665), (324, 606)],
        ellipsoid(465, 542, 206, 149, 105, 25),
        10,
        smooth=True,
    )
    collar.coat((0.043, 0.047, 0.073), 0.34)
    collar.groove([(305, 551), (462, 629), (624, 550)], 6, 7, True)
    rig.add(collar, "Collar")

    face = Sheet(
        [(281, 196), (639, 196), (621, 448), (460, 521), (306, 451)],
        ellipsoid(464, 350, 190, 229, 166, 8),
        5,
    )
    x, y = face.x, face.y
    flesh(face, 23, skin)
    face.h += 34 * bump(x, y, 464, 336, 19, 58) + 43 * bump(x, y, 464, 378, 24, 19)
    eyes = []
    for sign in (-1, 1):

        def at(dx, dy):
            return (464 + sign * dx, dy)

        face.h += 17 * bump(x, y, *at(28, 381), 12, 10) + 16 * bump(x, y, *at(93, 354), 41, 27)
        face.coat((0.039, 0.006, 0.002), 0, 0.55, 1.3 * bump(x, y, *at(23, 386), 8, 4))
        eye = Eye(
            at(39, 317),
            at(112, 308),
            12,
            9,
            None,
            (0.061, 0.024, 0.013),
            (0, -3),
            0.208,
            1.04,
        )
        eye.sink(face)
        eyes.append(eye)
        eyebrow(
            rig,
            face,
            [at(32, 293), at(68, 282), at(101, 278), at(124, 290)],
            14,
            rubber,
            56 + sign,
        )
    lip = face.oval(464, 437, 55, 17)
    face.h += 11 * bump(x, y, 464, 442, 39, 9) + 8 * bump(x, y, 464, 427, 35, 6)
    face.coat((0.34, 0.031, 0.023), 0, 0.32, (lip + 3) / 6)
    seam = face.groove([(410, 434), (448, 433), (464, 435), (480, 433), (519, 434)], 3, 6, True)
    face.coat((0.032, 0.003, 0.008), 0, 0.51, 1 - seam / 3)
    rig.add(face, "Pilot", skin=0.12)
    for eye in eyes:
        eye.build(rig)

    aperture = [(307, 258), (619, 258), (612, 395), (561, 462), (366, 462), (315, 394)]
    shell = ellipsoid(464, 312, 264, 299, 239, 42, 2.35)
    seal = Sheet(
        [(252, 199), (668, 199), (655, 421), (573, 517), (358, 517), (261, 416)],
        lambda x, y: shell(x, y) - 35,
        7,
        holes=[[(331, 276), (596, 276), (589, 383), (547, 452), (382, 452), (340, 384)]],
    )
    seal.coat(rubber, 0.28)
    rig.add(seal, "Pressure seal", 52)
    helmet = Sheet(
        [
            (225, 266),
            (273, 138),
            (372, 67),
            (548, 66),
            (668, 155),
            (706, 311),
            (661, 461),
            (564, 570),
            (458, 593),
            (339, 556),
            (238, 417),
        ],
        shell,
        13,
        smooth=True,
        holes=[aperture],
    )
    helmet.coat(steel, 0.51, 0.36)
    helmet.coat((0.064, 0.056, 0.093), 0.25, 0.45, np.clip((helmet.y - 467) / 45, 0, 1))
    for sign in (-1, 1):
        for off in [153, 173]:
            helmet.groove(
                [
                    (464 + sign * off, 122),
                    (464 + sign * (off + 7), 240),
                    (464 + sign * (off + 6), 375),
                ],
                4,
                5,
            )
        for y in [306, 345, 384]:
            helmet.groove([(464 + sign * 177, y), (464 + sign * 258, y - 12)], 5, 5)
        for x, y in [(120, 446), (83, 474), (163, 235)]:
            helmet.bolt(464 + sign * x, y, 8)
    helmet.coat(
        (0.021, 0.081, 0.122),
        0.61,
        0.31,
        helmet.lift(helmet.oval(464, 112, 59, 33), -6),
    )
    helmet.coat(
        (0.46, 0.49, 0.52),
        0.62,
        0.32,
        helmet.lift(
            [
                (414, 212),
                (414, 191),
                (449, 185),
                (453, 165),
                (474, 165),
                (482, 185),
                (513, 191),
                (513, 212),
            ],
            8,
        ),
    )
    for sign in (-1, 1):
        x = 464 + sign * 107
        rim = helmet.lift(helmet.oval(x, 461, 26, 25), 15)
        helmet.coat((0.25, 0.28, 0.31), 0.69, 0.29, rim)
        helmet.coat(rubber, 0.51, 0.43, helmet.lift(helmet.oval(x, 461, 16), -7))
        helmet.bolt(x, 461, 10)
        for j in range(4):
            y = 366 + j * 12
            helmet.groove([(464 + sign * 152, y), (464 + sign * 168, y - 4)], 4, 6)
    helmet.groove([(295, 438), (362, 492), (464, 503), (565, 492), (632, 438)], 5, 5, True)
    helmet.age(61, wear=0.24)
    rig.add(helmet, "Helmet", 39)
    brim = Sheet(
        [(286, 223), (463, 216), (644, 223), (636, 269), (464, 260), (293, 269)],
        lambda x, y: shell(x, y) + 11,
        6,
    )
    brim.coat(steel, 0.49, 0.36)
    brim.groove([(284, 251), (463, 245), (644, 251)], 3, 4, True)
    rig.add(brim, "Visor")
    rig.lamp((934, 155, 1142), (461, 370, 148), (1, 0.89, 0.77), 1830, 356)
    rig.lamp((385, 550, 1500), (464, 350, 127), (1, 0.71, 0.57), 1150, 309, gloss=False)
    rig.lamp((-356, 211, 465), (311, 431, 110), (0.45, 0.64, 1), 1050, 440)
    rig.lamp((1143, 555, 151), (664, 399, 114), (0.77, 0.31, 0.6), 1040, 300)


SCENES = {
    "JOBI40A": lambda s: arena(s, "tier"),
    "JOBI40B": lambda s: arena(s, "champion"),
    "JOBI41": lambda s: arena(s, "bonus"),
    **{stem: lambda s, key=stem: recorder(s, key) for stem in FEEDS},
    "JOBSING": array,
    "JOBSING2": lambda s: transport(s, False),
    "JOBSING3": lambda s: transport(s, True),
    "JOBWING": hiring,
    "JOB_GAIA": gaia,
    "JOB_VOID": void,
    "JPC_I06": flight,
    "JPC_LAK1": pilot,
    "JPICHAL2": landing,
}


def render(stem, proof):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    stage.settings(s, 1280 if proof else 3840, 4 if proof else 48, "OPTIX")
    s.cycles.use_adaptive_sampling = False
    s.cycles.transparent_max_bounces = 32
    s.cycles.denoiser = "OPTIX"
    s.cycles.use_auto_tile = False
    s.render.resolution_y = 805 if proof else 2415
    s.render.resolution_percentage = 40 if proof else 100
    s.view_settings.exposure = -0.82
    s.camera.location = (0, -74, 0)
    s.camera.data.lens = 67
    s.camera.data.shift_y = 0
    s.camera.data.clip_end = 1024
    SCENES[stem](s)
    if stem == "JPC_I06":
        sun(s, "Underbelly", (-2, -4, -6), 3.9, (1, 0.65, 0.47))
        sun(s, "Reflected light", (0.24, -1, 0.38), 3.2, (1, 0.81, 0.74))
    if stem in {"JPC_I06", "JOB_GAIA", "JOB_VOID", "JPICHAL2"}:
        brighten_worlds(s, 0.57 if stem != "JPICHAL2" else 0.69)
    folder = WORK if proof else WORK / "masters"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (stem.lower() + ".png")
    s.render.filepath = str(path)
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(stem)
    path.write_bytes(strip_png_text(path.read_bytes()))
    if not proof:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "python",
                "-c",
                "from PIL import Image; import sys; im=Image.open(sys.argv[1]).convert('RGB'); "
                "im.info.clear(); im.resize((1280,805),Image.Resampling.LANCZOS).save(sys.argv[2])",
                str(path),
                str(OUTPUT / path.name),
            ],
            check=True,
        )


if __name__ == "__main__":
    if bpy.app.version != (3, 3, 1) or not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use Blender 3.3.1 in background mode with --factory-startup")
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*")
    parser.add_argument("--proof", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    for name in args.names or SCENES:
        render(name, args.proof)

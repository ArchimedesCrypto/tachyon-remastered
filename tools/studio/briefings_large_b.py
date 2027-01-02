"""Wide regional passes, mission stills and Fenris Arena placards.

Blender 3.3.1 -b --factory-startup --python-exit-code 1 -P tools/studio/briefings_large_b.py
Append -- [STEM ...] [--proof] to select cards or render private framing proofs.
Uses Windows and Office fonts locally. No game data enters the renders.
"""

import argparse
from functools import partial
from math import cos, pi, radians, sin, tau
import os
from pathlib import Path
from random import Random
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
# ruff: noqa: E402
from tools.studio import briefing, celestial, relief, stage
from tools.studio.briefings_arena import transit
from tools.studio.briefings_faithful_b import paint
from tools.studio.briefings_galspan import girder, grade
from tools.studio.briefings_large import drive_color, flare, hull, ship
from tools.studio.briefings_story import sky
from tools.studio.scrub import strip_png_text
from tools.studio.wingmen_portraits import Pilot

OUTPUT = ROOT / "assets/studies/briefings_large_b/r01"
PROOFS = ROOT / ".local/briefing-review/large_b"
BLACK = (0, 0, 0)
STEEL = (0.21, 0.21, 0.25)


def point(s, x, y, depth):
    """Graphic elements use texel coordinates in the 256 by 161 aperture."""
    return celestial.plane(s, x / 256, 1 - y / 161, depth)[0]


def path(s, points, width, mat, depth=-15, closed=False):
    curve = bpy.data.curves.new(mat.name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = celestial.plane(s, 0, 0, depth)[1] * width / 512
    curve.bevel_resolution = 3
    line = curve.splines.new("POLY")
    line.points.add(len(points) - 1)
    for vertex, (x, y) in zip(line.points, points):
        vertex.co = (*point(s, x, y, depth), 1)
    line.use_cyclic_u = closed
    curve.materials.append(mat)
    stage.item(mat.name, curve, s.collection)


def lettering(s, label, font, box, mat, spacing=1, depth=-30):
    """Fit ink bounds, avoiding font-dependent ascender and baseline offsets."""
    x, y, w, h = box
    text = bpy.data.curves.new(label, "FONT")
    text.body = label
    text.font = bpy.data.fonts.load(
        str(Path(os.environ["WINDIR"]) / "Fonts" / font), check_existing=True
    )
    text.shear = 0.12 if font == "cour.ttf" else 0
    text.space_character = spacing
    text.offset = .012 if font == "AGENCYR.TTF" else 0
    text.extrude = 0.009
    text.bevel_depth = 0.002
    text.bevel_resolution = 3
    text.materials.append(mat)
    obj = stage.item(label, text, s.collection)
    obj.rotation_euler.x = pi / 2
    bpy.context.view_layer.update()
    lo, hi = Vector(obj.bound_box[0]), Vector(obj.bound_box[6])
    unit = celestial.plane(s, 0, 0, depth)[1] / 256
    obj.scale = (w * unit / (hi.x - lo.x), h * unit / (hi.y - lo.y), h * unit)
    obj.location = point(s, x, y, depth) - Vector(
        (lo.x * obj.scale.x, 0, hi.y * obj.scale.y)
    )


def arena(s, lines=(), number=None):
    sky(s, 34, stars=0, base=BLACK)
    hull.sun(s, "Reflection", (-0.5, -1, 0.9), 3, (0.77, 0.88, 1))
    alloy = paint("Pitted titanium", (0.23, 0.32, 0.45), 0.74)
    g = celestial.Shader(alloy)
    p = g.node("TexCoord").outputs["Window"]
    oxidation = g.noise(p, 39, 6, 0.68)
    steel = g.ramp(
        oxidation,
        [
            (0.25, (0.003, 0.004, 0.009)),
            (0.48, (0.088, 0.13, 0.19)),
            (0.7, (0.32, 0.46, 0.64)),
        ],
    )
    angle = g.vector("DOT_PRODUCT", p, (0.4, 0.63, 0))
    glint = g.ramp(
        angle,
        [
            (0.15, BLACK),
            (0.32, (0.69, 0.69, 0.69)),
            (0.57, (0.08, 0.08, 0.08)),
            (0.8, (1, 1, 1)),
        ],
    )
    g.wire(
        g.node("OutputMaterial").inputs[0],
        g.glow(g.blend("MULTIPLY", steel, glint), 1.15),
    )
    # Canted orbital band and faceted three-point insignia.
    ring = [
        (132 + 78 * cos(t) - 31 * sin(t), 80 + 44 * cos(t) + 51 * sin(t))
        for t in np.arange(0, tau, 0.02)
    ]
    path(s, ring, 7, alloy, 0, True)
    for a, b, c in [
        ((102, 19), (149, 68), (126, 65)),
        ((77, 121), (132, 72), (149, 80)),
        ((198, 137), (158, 64), (141, 75)),
    ]:
        mesh = bpy.data.meshes.new("Fin")
        mid = ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)
        mesh.from_pydata(
            [point(s, *v, -4) for v in (a, b, c, mid)], [], [(0, 1, 3), (0, 3, 2)]
        )
        mesh.materials.append(alloy)
        mesh.materials.append(paint("Shadow bevel", (0.035, 0.064, 0.11), 0.2, 0.45))
        mesh.polygons[1].material_index = 1
        stage.item("Fin", mesh, s.collection)
    white = paint("Pearl", (1, 0.98, 0.85), 0.15, 5)
    lettering(s, "THE FENRIS", "times.ttf", (72, 42, 117, 7), white, 1.85)
    for width, height, rgb, z in [
        (1.65, 0.17, (0.016, 0.042, 1.06), -17),
        (1.05, 0.129, (0.11, 0.32, 1.2), -19),
        (0.42, 0.16, (0.5, 1.8, 3), -21),
    ]:
        flare(s, 0.5, 1 - 64 / 161, width, height, 0, rgb, z)
    lettering(s, "ARENA", "BOD_BLAR.TTF", (13, 56, 229, 17), white, 1.09)
    red = paint("Vermilion", (1, 0.001, 0.009), 0.1, 4.3)
    for label, box in lines:
        lettering(s, label, "AGENCYR.TTF", box, red, 1.27)
    if number:
        path(
            s,
            [(127 + 13 * cos(t), 119 + 13 * sin(t)) for t in np.arange(0, tau, 0.04)],
            1.5,
            red,
            -25,
            True,
        )
        lettering(s, str(number), "AGENCYR.TTF", (123, 111, 8, 16), red)
    glare = s.node_tree.nodes.get("Glare")
    glare.threshold = 0.26
    glare.mix = -0.42


ROUTES = {
    "F/B-001-003": (
        (1, 0.58, 0.24),
        [
            (0.38, 0.4, 0.49, 0.58, (0.36, 0.09, 0.014)),
            (0.23, 0.46, 0.13, 0.26, (2, 0.98, 0.31)),
            (0.55, 0.93, 0.24, 0.36, (0.81, 0.35, 0.07)),
            (0.88, 0.69, 0.16, 0.33, (0.29, 0.07, 0.01)),
        ],
    ),
    "G/H-001-008": (
        (1, 0.86, 0.85),
        [
            (0.32, 0.58, 0.74, 0.87, (0.21, 0.044, 0.19)),
            (0.61, 0.69, 0.57, 0.68, (0.04, 0.077, 0.4)),
            (0.46, 0.51, 0.32, 0.39, (1, 0.31, 0.014)),
            (0.29, 0.27, 0.24, 0.23, (1.9, 1.6, 1.8)),
        ],
    ),
    "G/R-006-008": (
        (1, 0.66, 0.53),
        [
            (0.47, 0.65, 0.58, 0.95, (0.94, 0.015, 0.023)),
            (0.71, 0.45, 0.24, 0.74, (3, 0.57, 0.21)),
            (0.64, 0.32, 0.19, 0.32, (5, 3.5, 2)),
            (0.91, 0.98, 0.24, 0.53, (0.2, 0.02, 0.21)),
        ],
    ),
    "G/F-002-001": (
        (0.56, 0.72, 1),
        [
            (0.49, 0.54, 0.51, 1, (0.006, 0.043, 0.26)),
            (0.76, 0.54, 0.39, 0.86, (0.115, 0.019, 0.165)),
            (0.87, 0.58, 0.15, 0.28, (0.76, 0.62, 0.85)),
            (0.67, 0.15, 0.17, 0.28, (0.29, 0.022, 0.102)),
        ],
    ),
}


def passport(s, code):
    tint, clouds = ROUTES[code]
    sky(s, 17 + list(ROUTES).index(code), *clouds, base=BLACK, stars=0)
    if code == "G/H-001-008":
        flare(s, 0.49, 0.43, 0.69, 0.68, 0, (2.5, 0.45, 0.006), 51)
        flare(s, 0.51, 0.38, 0.46, 0.28, 15, (.83, .23, .012), 48)
        flare(s, 0.12, 0.37, 0.39, 0.3, 0, (0.62, 0.53, 0.45), 46)
    elif code == "G/F-002-001":
        flare(s, 0.51, 0.44, 0.93, 1.01, 0, (0.025, 0.29, 1.18), 49)
    elif code == "F/B-001-003":
        flare(s, 0.38, 0.26, 0.43, 0.46, 0, (0.3, 0.09, 0.02), 46)
    hot = paint("Portal", tint, 0, 2.2)
    for radius, width in [(52, 1.54), (50, 0.37), (54, 0.32)]:
        path(
            s,
            [
                (128 + radius * cos(a), 91 + radius * sin(a))
                for a in np.arange(0, tau, 0.02)
            ],
            width,
            hot,
            0,
            True,
        )
    for angle in (-90, 20, 160):
        for radius in range(57, 72, 2):
            path(
                s,
                [
                    (128 + radius * cos(a), 91 + radius * sin(a))
                    for a in np.arange(radians(angle - 23), radians(angle + 23), 0.01)
                ],
                1.55,
                hot,
                -1,
            )
        a = radians(angle)
        flare(
            s,
            (128 + 64 * cos(a)) / 256,
            1 - (91 + 64 * sin(a)) / 161,
            0.42,
            0.22,
            angle + 90,
            tint,
        )
    lettering(
        s,
        code,
        "cour.ttf",
        (3, 3, 110, 11),
        paint("Route", (1, 1, 0.94), 0, 5),
        1.21,
    )
    # Broadcast raster at the original two-row pitch.
    mat = bpy.data.materials.new("Scanlines")
    g = celestial.Shader(mat)
    y = g.vector("DOT_PRODUCT", g.node("TexCoord").outputs["Window"], (0, 161 * pi, 0))
    f = g.op("ADD", 0.62, g.op("MULTIPLY", 0.31, g.op("COSINE", y, 0)))
    transparent = g.node("BsdfTransparent")
    g.wire(transparent.inputs[0], g.blend("MULTIPLY", (1, 1, 1, 1), f))
    g.wire(g.node("OutputMaterial").inputs[0], transparent.outputs[0])
    center, span = celestial.plane(s, 0.5, 0.5, -46)
    bpy.ops.mesh.primitive_plane_add(
        size=span * 1.01, location=center, rotation=(pi / 2, 0, 0)
    )
    bpy.context.object.data.materials.append(mat)
    glare = s.node_tree.nodes.get("Glare")
    glare.threshold = .28
    glare.mix = -.23
    glare.size = 8


def vortex(s):
    transit(s, "JOBFR27T")
    sky(
        s,
        16,
        (0.06, 0.85, 0.33, 0.56, (0.043, 0.13, 0.1)),
        (0.13, 0.95, 0.22, 0.25, (0.21, 0.17, 0.09)),
        stars=0.12,
    )
    drive_color((0.11, 0.002, 0.18), ("Signal", "Drive"))
    for obj in s.objects:
        if obj.instance_type == "COLLECTION":
            obj.rotation_quaternion = hull.turn(s, (1.14, -1, 0.05), 172)
            obj.scale *= 1.09
            obj.location = point(s, 110, 86, 0)
        elif obj.type == "MESH":
            obj.location = point(s, 111, 85, obj.location.y)
    for node in bpy.data.materials["Ion front"].node_tree.nodes:
        if node.type == "VALTORGB":
            for e, c in zip(
                node.color_ramp.elements,
                [
                    (5, 4, 8),
                    (0.04, 0.005, 0.15),
                    (0.05, 0.001, 0.17),
                    (0.15, 0.002, 0.6),
                    (0.58, 0.005, 1.5),
                    (1.4, 0.1, 3),
                    (4, 0.28, 4),
                    BLACK,
                ],
            ):
                e.color = (*c, 1)
            node.color_ramp.elements[1].position = 0.036
    bpy.data.objects["Plane"].scale *= 1.21
    for angle in (0, 45, 90, 135):
        flare(s, 0.434, 0.472, 0.127, 0.012, angle, (1.2, 1.3, 2.3), -15 - angle / 50)
    s.view_settings.exposure = -1.48


def yard(s):
    sky(
        s,
        91,
        (0.21, 0.67, 0.26, 0.32, (0.04, 0.065, 0.19)),
        (0.38, 0.59, 0.15, 0.29, (0.76, 0.34, 0.11)),
        (0.45, 0.49, 0.13, 0.31, (0.17, 0.39, 0.67)),
        stars=0.29,
    )
    girder_mat = paint("Gantry", STEEL)
    for a, b in [
        ((0.535, 0), (0.535, 0.94)),
        ((0.16, 0.78), (0.845, 0.78)),
        ((0.16, 0.78), (0.16, 1)),
        ((0.845, 0.78), (0.845, 1)),
        ((0.16, 0.16), (0.84, 0.16)),
    ]:
        girder(s, a, b, 0.014, 18, girder_mat)
    ship(
        s,
        "orbital_shipyard",
        0.526,
        0.198,
        0.55,
        (14, -9, 3),
        0,
        STEEL,
        9,
        scale=(1, 1, 0.65),
    )
    ship(s, "comms_satellite", 0.536, 0.838, 0.25, (6, -14, 4), 0, STEEL, 7)
    ship(s, "repair_platform", 0.725, 0.777, 0.24, (9, -12, 6), -21, STEEL, 4, bank=70)
    ship(s, "bora_cruiser", 0.53, 0.45, 0.395, (-16, -7, 7), 9, STEEL, -5)
    ship(s, "gun_platform", 0.533, 0.55, 0.153, (3, -15, 5), 0, STEEL, 4)
    for y in (0.87, 0.96):
        girder(s, (0.41, y), (0.64, y), 0.007, 16, girder_mat)
    for x in (0.44, 0.535, 0.61):
        ship(s, "nav_buoy", x, 0.87, 0.044, (5, -16, 3), 0, STEEL, 10)
    briefing.light(s, (.92, .82, .74), (.67, .77, .92))
    hull.sun(s, "Gantry rim", (-2, 3, 4), 6.4, (.55, .75, 1))
    hull.sun(s, "Dock work lights", (2, -4, -1), 3.4, (1, .78, .54))


def schematic(s):
    sky(
        s,
        6,
        (0.62, 0.5, 0.7, 1, (0.066, 0.007, 2.5)),
        base=(0.098, 0.043, 1.46),
        stars=0,
    )
    ship(
        s,
        "galspan_carrier",
        0.489,
        0.495,
        0.938,
        (-18, -4, 5),
        0,
        STEEL,
        scale=(1, 1, 1.52),
    )
    mat = paint("Docking spars", STEEL)
    for x, y, dx in [
        (0.17, 0.86, 0.22),
        (0.265, 0.918, 0.28),
        (0.17, 0.10, 0.22),
        (0.265, 0.044, 0.28),
    ]:
        girder(s, (x, 0.5), (x, y), 0.009, -13, mat)
        girder(s, (x, y), (x + dx, y + (0.5 - y) * 0.155), 0.009, -13, mat)
    for a, b in [
        ((0.66, 0.64), (0.61, 0.96)),
        ((0.55, 0.22), (0.65, 0.78)),
        ((0.10, 0.4), (0.24, 0.27)),
    ]:
        girder(s, a, b, 0.009, -12, mat)
    for m in bpy.data.materials:
        if not m.users:
            continue
        g = celestial.Shader(m)
        edges = g.node("Wireframe")
        edges.use_pixel_size = True
        edges.inputs[0].default_value = 0.65
        shade = g.node("LayerWeight").outputs["Facing"]
        color = g.ramp(shade, [(0, (0.081, 0.018, 0.31)), (1, (0.028, 0.004, 0.101))])
        ink = g.blend("MIX", color, (0.002, 0, 0.011, 1), edges.outputs[0])
        g.wire(g.node("OutputMaterial").inputs[0], g.glow(ink))
    grade(s, (1, 1, 1), (0.013, 0.001, 0.031))


class Captain(Pilot):
    """Carry the facial relief over the crown without a helmet seam."""

    def plate(self, points, z, color, *args):
        if z == 15:
            crown = [(20 * cos(t), 27 * sin(t)) for t in np.linspace(-pi, 0, 21)]
            points = crown + [
                (19, 17),
                (14, 26),
                (6, 31),
                (-6, 31),
                (-14, 26),
                (-19, 17),
            ]
        return super().plate(points, z, color, *args)


class PortraitRig(relief.Rig):
    def add(self, sheet, name, *args, **kwargs):
        if name == "Face":
            # Reduce the high-frequency pore relief at this framing.
            sheet.h -= 0.67 * (sheet.noise(1280, 5, 2) - 0.5) + 0.93 * (
                sheet.noise(1281, 26, 4) - 0.5
            )
            x, y = (sheet.x - 451) / 7.6, (sheet.y - 397) / 7.6
            beard = np.maximum(y - 22 + abs(x) * 0.72, 3 - abs(y - 15) - abs(x) * 0.15)
            beard = np.clip(beard + sheet.noise(37, 5, 3) * 2, 0, 1)
            beard *= np.clip(abs(y - 18) + abs(x) * 0.17 - 1, 0, 1)
            sheet.color *= (1 - beard * (0.63 + sheet.noise(39, 3, 2) * 0.19))[
                ..., None
            ]
        return super().add(sheet, name, *args, **kwargs)


def portrait(s):
    rig = PortraitRig(s, -0.84)
    rig.camera.data.dof.use_dof = False
    sky(
        s,
        51,
        (0.18, 0.13, 0.79, 0.53, (0.13, 0.18, 0.38)),
        (0.29, 0.129, 0.44, 0.193, (8, 7, 11)),
        stars=9,
    )
    pilot = Captain(rig, 6)
    pilot.origin = np.array([451, 397])
    pilot.k = 7.6
    pilot.rot = np.eye(2)
    pilot.turn = 0
    skin = (0.42, 0.183, 0.084)

    def part(name, outline, z, color, convex):
        sheet = pilot.plate(outline, z, color, 1, convex, 0.025, 0.46)
        sheet.h += sheet.noise(51, 8, 3, 2) * 0.18
        rig.add(sheet, name)

    part(
        "Tunic",
        [
            (-72, 51),
            (-55, 37),
            (-24, 29),
            (-15, 23),
            (15, 23),
            (24, 29),
            (55, 37),
            (72, 51),
        ],
        -5,
        (0.004, 0.006, 0.011),
        5,
    )
    part(
        "Collar",
        [(-22, 49), (-20, 28), (-15, 20), (15, 20), (21, 27), (24, 49)],
        -2,
        (0.018, 0.001, 0.003),
        4,
    )
    part("Neck", [(-16, 18), (16, 18), (14, 31), (0, 40), (-15, 31)], 2, skin, 8)
    for side in (-1, 1):
        part(
            "Ear",
            [(side * x, y) for x, y in [(18, -4), (23, -5), (22, 8), (18, 12)]],
            5,
            skin,
            4,
        )
    pilot.face()
    target = (451, 397, 90)
    rig.lamp((378, 599, 804), target, (0.61, 0.77, 1), 254, 145, reflection=True)
    rig.lamp((-251, 476, 470), target, (1, 0.84, 0.66), 902, 251)
    rig.lamp((574, 288, 1540), target, (0.72, 0.8, 1), 673, 419, gloss=False)
    rig.lamp((414, 931, 234), target, (1, 0.68, 0.46), 623, 184)


def casino(s):
    sky(s, 11, stars=0.13, base=BLACK)
    ship(s, "colony_station", 0.49, 0.265, 0.56, (6, -15, 5), 0, (0.14, 0.19, 0.15), 26)
    girder(s, (0.49, 0.71), (0.49, 0.35), 0.022, 9, paint("Core", (0.07, 0.1, 0.08)))
    ship(s, "gun_platform", 0.493, 0.413, 0.19, (3, -16, 8), 0, (0.15, 0.19, 0.12), 3)
    steel = paint("Night steel", (0.042, 0.076, 0.071))
    # Randomized occupancy behind the service ribs.
    g = celestial.Shader(steel)
    coord = g.vector("MULTIPLY", g.node("TexCoord").outputs["Generated"], (48, 48, 22))
    cell = g.vector("FLOOR", coord, (0, 0, 0))
    noise = g.node("TexWhiteNoise")
    g.wire(noise.inputs[0], cell)
    edge = g.vector("FRACTION", coord, (0, 0, 0))
    row = g.vector("DOT_PRODUCT", edge, (0, 0, 1))
    lamps = g.ramp(
        noise.outputs[0],
        [
            (0.64, (0.004, 0.014, 0.019)),
            (0.67, (0.087, 0.3, 0.54)),
            (0.84, (0.51, 0.81, 1)),
            (0.95, (1, 0.73, 0.03)),
        ],
    )
    g.wire(
        g.node("OutputMaterial").inputs[0], g.glow(lamps, g.op("LESS_THAN", row, 0.51))
    )
    light = paint("Windows", (0.57, 0.89, 1), 0, 2.9)
    gold = paint("Gold signs", (1, 0.72, 0.012), 0, 2.4)
    rng = Random(11)
    for x, y, r, h, decks, d in [
        (125, 39, 40, 36, 1, 0),
        (69, 96, 12, 34, 5, 1),
        (105, 83, 10, 34, 5, 3),
        (200, 105, 13, 46, 6, 0),
        (159, 115, 16, 57, 7, -14),
    ]:
        unit = celestial.plane(s, 0, 0, d)[1] / 256
        pos = point(s, x, y, d)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=12, radius=r * unit, depth=h * unit, location=pos
        )
        bpy.context.object.data.materials.append(steel)
        for row in range(decks + 1):
            z = (row / decks - 0.5) * h
            bpy.ops.mesh.primitive_torus_add(
                major_radius=r * unit,
                minor_radius=0.39 * unit,
                location=pos + Vector((0, 0, z * unit)),
            )
            bpy.context.object.data.materials.append(gold if row == decks else light)
        for j in range(36):
            a = tau * j / 36
            at = pos + Vector((cos(a) * r * unit, sin(a) * r * unit, 0))
            girder_height = h if decks == 1 else h * 0.85
            bpy.ops.mesh.primitive_cube_add(size=unit, location=at)
            obj = bpy.context.object
            obj.scale = (0.54, 0.54, girder_height)
            obj.data.materials.append(
                rng.choice([gold, light]) if j % 8 == 0 else steel
            )
        ship(
            s,
            "nav_buoy",
            x / 256,
            1 - (y - h * 0.5) / 161,
            r / 245,
            (3, -13, 4),
            0,
            STEEL,
            d + 4,
        )
    briefing.light(s, (0.17, 0.28, 0.14), (0.24, 0.52, 0.71))


SCENES = {
    "JOBFRN27": partial(passport, code="F/B-001-003"),
    "JOBG16": vortex,
    "JOBGAL07": partial(passport, code="G/H-001-008"),
    "JOBGAL08": partial(passport, code="G/R-006-008"),
    "JOBGAL09": partial(passport, code="G/F-002-001"),
    "JOBGC01B": yard,
    "JOBGC06": schematic,
    "JOBGC51": portrait,
    "JOBI11": casino,
    "JOBI34A": arena,
    "JOBI34B": partial(
        arena,
        lines=(
            ("DON'T DELAY, SIGN UP", (25, 86, 203, 16)),
            ("TODAY!", (95, 111, 67, 16)),
        ),
    ),
    "JOBI35A": partial(
        arena, lines=(("QUALIFIER ROUND", (31, 86, 189, 16)),), number=2
    ),
    "JOBI35B": partial(
        arena,
        lines=(
            ("T O U R N A M E N T", (29, 86, 197, 19)),
            ("SEASON", (91, 109, 75, 16)),
        ),
    ),
    **{
        f"JOBI{35 + i}": partial(arena, lines=(("TIER", (108, 86, 39, 16)),), number=i)
        for i in range(1, 5)
    },
}


def render(stem, proof):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    stage.settings(s, 1280, 4 if proof else 64, "OPTIX")
    s.cycles.use_adaptive_sampling = False
    s.cycles.denoiser = "OPTIX"
    s.render.resolution_y = 805
    s.render.resolution_percentage = 40 if proof else 100
    s.view_settings.exposure = -0.82
    s.camera.location = (0, -74, 0)
    s.camera.data.lens = 67
    s.camera.data.shift_y = 0
    s.camera.data.clip_end = 1024
    SCENES[stem](s)
    output = (PROOFS if proof else OUTPUT) / (stem.lower() + ".png")
    output.parent.mkdir(parents=True, exist_ok=True)
    s.render.filepath = str(output)
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(stem)
    output.write_bytes(strip_png_text(output.read_bytes()))


if __name__ == "__main__":
    if bpy.app.version != (3, 3, 1):
        raise RuntimeError("Use Blender 3.3.1")
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*")
    parser.add_argument("--proof", action="store_true")
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    for name in args.names or SCENES:
        render(name.upper(), args.proof)

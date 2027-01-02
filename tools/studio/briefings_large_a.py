"""Wide Job Board A. Blender 3.3.1, independent studies and procedural displays.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/briefings_large_a.py
Append -- [STEM ...] [--proof] for selected cards or small private previews.
Station plans and screen graphics use 256 by 161 aperture coordinates, origin top left.
"""

import argparse
from math import pi, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
# ruff: noqa: E402
from tools.studio import celestial, stage
from tools.studio import briefings_faithful_a as hull
from tools.studio.briefings_bora import haze
from tools.studio.briefings_faithful_b import beam, gantry, paint
from tools.studio.briefings_galspan import grade
from tools.studio.briefings_large import (
    ship,
    flare,
    drive_color,
    SLATE,
    BRONZE,
    PURPLE,
    INDIGO,
)
from tools.studio.briefings_story import sky
from tools.studio.scrub import strip_png_text

OUTPUT = ROOT / "assets/studies/briefings_large_a/r01"
PROOFS = ROOT / ".local/briefing-review/large_a"


class Surface(celestial.Shader):
    def __init__(self, tree):
        self.tree = tree
        self.slot = len(tree.nodes)


class Yard:
    """Plated pressure vessels and truss runs, located on separate focus planes."""

    def __init__(self, s):
        self.s = s
        self.steel = paint("Steel", (0.22, 0.21, 0.24))
        self.dark = paint("Graphite", (0.061, 0.055, 0.065))
        self.trim = paint("Safety", (0.36, 0.31, 0.28))
        self.light = paint("Strip", (1, 0.79, 0.56), 0, 0.83)

    def point(self, x, y, depth=0):
        return celestial.plane(self.s, x / 256, 1 - y / 161, depth)[0]

    def bridge(self, a, b, w, n=8):
        p, q = self.point(*a), self.point(*b)
        thickness = w * celestial.plane(self.s, 0, 0, (p.y + q.y) / 2)[1] / 256
        beam(self.s.collection, p, q, thickness * 0.78, thickness * 0.81, self.dark)
        gantry(self.s, p, q, thickness, n)

    def drum(self, x, y, d, r, tilt, profile, sides=16):
        """Lathe section list from the lower rim to the top. Radius is in plan units."""
        axis = Vector((0, -np.sin(radians(tilt)), np.cos(radians(tilt))))
        origin = self.point(x, y, d)
        unit = celestial.plane(self.s, 0, 0, d)[1] * r / 256
        for low, high, base, top, mat in profile:
            bpy.ops.mesh.primitive_cone_add(
                vertices=sides,
                radius1=unit * base,
                radius2=unit * top,
                depth=(high - low) * unit,
                location=origin + axis * (low + high) * unit / 2,
                rotation=(radians(tilt), 0, pi / sides),
            )
            obj = bpy.context.object
            obj.data.materials.append(
                (self.steel, self.dark, self.trim, self.light)[mat]
            )
            obj.modifiers.new("Lip", "BEVEL").width = unit * 0.015

    @staticmethod
    def windows(materials, scale, power=1):
        """Recessed light strips punctuate the unlit floors."""
        for mat in materials:
            tree = mat.node_tree
            for shader in [n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"]:
                g = Surface(tree)
                uv = g.node("TexCoord").outputs["Object"]
                pos = g.vector("MULTIPLY", uv, (scale, scale, 2 * scale))
                cells = g.node("TexVoronoi")
                cells.distance = "CHEBYCHEV"
                cells.inputs["Scale"].default_value = 1
                cells.inputs["Randomness"].default_value = 0
                g.wire(cells.inputs["Vector"], pos)
                channel = g.node("SeparateRGB")
                g.wire(channel.inputs[0], cells.outputs["Color"])
                on = g.op("GREATER_THAN", channel.outputs[0], 0.73)
                lit = g.op("LESS_THAN", cells.outputs["Distance"], 0.28)
                for link in list(shader.inputs["Emission"].links):
                    tree.links.remove(link)
                g.wire(
                    shader.inputs["Emission Strength"],
                    g.op("MULTIPLY", power, g.op("MULTIPLY", on, lit)),
                )
                shader.inputs["Emission"].default_value = (0.83, 0.77, 1, 1)

    def finish(self):
        panels = [
            o
            for o in self.s.objects
            if o.type == "MESH"
            and o.active_material in (self.steel, self.dark, self.trim)
        ]
        hull.repaint(panels, {"*": ((1, 1, 1), 0.8, 1)})
        hull.hull_plates(panels, 0.52, 0.72)
        hull.sun(self.s, "Dock key", (-0.8, -0.6, 1), 4.3, (1, 0.88, 0.84))
        hull.sun(self.s, "Edge", (0.7, 0.5, 0.4), 3.1, (0.52, 0.61, 1))
        hull.sun(self.s, "Bounce", (0, -1, -0.3), 1.65, (0.86, 0.85, 1))


def drydock(s):
    sky(
        s,
        19,
        (1, 0.66, 0.27, 0.75, (0.102, 0.18, 0.4)),
        (0.99, 1, 0.16, 0.24, (1.8, 0.85, 0.4)),
        stars=0.42,
    )
    yard = Yard(s)
    ship(
        s,
        "bora_destroyer",
        0.535,
        0.508,
        0.764,
        (-21, -3, 6),
        1,
        BRONZE,
        18,
        scale=(1, 1, 1.1),
    )
    for i in range(7):
        a, b = (
            yard.point(-18 + i * 6, 80 + i * 3, -3),
            yard.point(237 - i * 6, 105 + i * 4, -3),
        )
        beam(s.collection, a, b, 1.9, 0.87, yard.steel)
    for i in range(9):
        x = 12 + 25 * i
        y = 93 + 3 * i
        yard.bridge((x, y, -8), (x - 5, y - 14, -8), 2.6, 3)
        yard.bridge((x, y, -8), (x + 7, y - 10, -8), 2, 3)
    for a, b, w in [
        ((-12, 37), (64, 11), 6),
        ((64, 11), (174, 28), 6),
        ((64, 11), (64, 141), 5),
        ((174, 28), (174, 48), 3),
        ((-20, 42), (50, 45), 4),
        ((-20, 116), (89, 150), 13),
        ((89, 150), (216, 122), 9),
        ((-12, 82), (205, 122), 7),
    ]:
        yard.bridge((*a, -19), (*b, -19), w)
    for x, y, w in [(64, 11, 13), (174, 28, 8), (50, 46, 6)]:
        yard.bridge((x - w / 2, y, -21), (x + w / 2, y, -21), w, 1)
        for k in (-1, 1):
            beam(
                s.collection,
                yard.point(x - w / 2, y - k * w / 2, -23),
                yard.point(x + w / 2, y + k * w / 2, -23),
                0.14,
                0.14,
                yard.trim,
            )
    yard.finish()
    hull.sun(s, "Dock rim", (-1, 2, 3), 3.6, (.74, .86, 1))


def rift(s):
    sky(
        s,
        92,
        (0.28, 0.85, 0.41, 0.26, PURPLE),
        (0.7, 0.83, 0.31, 0.36, INDIGO),
        (0.84, 0.37, 0.31, 0.47, (0.102, 0.037, 0.35)),
        (0.51, 0.16, 0.34, 0.27, INDIGO),
        (0.15, 0.31, 0.25, 0.16, (0.21, 0.003, 0.096)),
        stars=0.41,
    )


POD = [
    (-0.53, -0.45, 0.7, 0.91, 1),
    (-0.45, 0.2, 0.92, 1, 0),
    (0.2, 0.31, 1, 1, 1),
    (0.31, 0.36, 0.88, 0.88, 2),
    (0.36, 0.52, 0.73, 0.56, 0),
    (0.52, 0.74, 0.31, 0.22, 1),
]
CORE = [
    (-1.2, -0.86, 0.47, 0.94, 0),
    (-0.86, -0.75, 1, 1, 1),
    (-0.75, 0.48, 0.95, 0.92, 0),
    (0.48, 0.93, 0.92, 0.74, 0),
    (0.93, 1, 0.75, 0.75, 1),
    (1, 2.9, 0.51, 0.51, 0),
]


def refinery(s):
    rift(s)
    yard = Yard(s)
    yard.drum(136, 76, 0, 39, 31, CORE, 8)
    yard.drum(136, 166, 0, 54, 30, POD)
    pods = [(58, 50, 3, 24), (142, 22, 21, 26), (218, 76, 2, 27), (110, 124, -17, 31)]
    for i, (x, y, d, r) in enumerate(pods):
        yard.bridge((x, y, d), pods[i - 1][:3], 14)
    for x, y, d, r in pods:
        yard.drum(x, y, d, r, 35, POD)
        yard.bridge((x, y - 8, d), (x + 3, y - 19, d), 6, 3)
    for x in (112, 121, 139, 149):
        yard.drum(x, 24, -7, 5, 0, [(-5, 7, 1, 1, 0), (-3, -2.7, 1.1, 1.1, 2)])
    yard.windows([yard.steel], 1.9, 0.32)
    yard.finish()


def relay(s):
    rift(s)
    yard = Yard(s)
    for x, y, d, k in [(117, 47, 30, 0.71), (69, 64, -8, 1), (208, 57, -5, 0.94)]:
        for offset in (-1, 1):
            yard.bridge((x, y, d), (x + offset * 25 * k, y - 3, d), 8 * k, 4)
        yard.bridge((x, y - 42 * k, d), (x, y + 119 * k, d), 5 * k, 18)
        for dx in (-18, -9, 7, 17):
            yard.drum(x + dx * k, y - 2, d, 4 * k, 14, POD, 8)
        for dy in (-11, 9, 30, 38, 85):
            yard.drum(x, y + k * dy, d, 6 * k, 18, POD, 10)
        for dx in (-4, 4):
            beam(
                s.collection,
                yard.point(x + dx, y - 27 * k, d),
                yard.point(x + dx, y + 84 * k, d),
                0.19,
                0.19,
                yard.steel,
            )
        for dy, r in [(0, 11), (22, 8), (50, 21), (72, 20), (93, 7)]:
            yard.drum(x, y + k * dy, d, r * k, 17, POD, 12)
        yard.bridge((x, y + 60 * k, d), (127, 110, 13), 8, 7)
    yard.drum(
        127,
        100,
        12,
        27,
        19,
        [
            (-1.26, -1, 0.93, 0.72, 0),
            (-1, 0, 0.72, 0.38, 1),
            (0, 0.74, 0.39, 1.1, 0),
            (0.74, 0.86, 1.1, 0.86, 0),
        ],
        8,
    )
    ship(s, "bora_station", 0.498, 0.383, 0.23, (-6, -14, 9), 0, SLATE, 8)
    yard.windows([yard.dark, yard.steel], 2.25, 0.44)
    yard.finish()
    hull.sun(s, "Tower fill", (-1, -1, 0.45), 2.8, (0.92, 0.83, 1))


def gunship(s):
    sky(s, 72, stars=0.28)
    ship(
        s,
        "bora_carrier",
        0.5,
        0.531,
        0.73,
        (-14, -15, 14),
        6,
        (0.63, 0.49, 0.51),
        scale=(1.18, 1, 0.75),
    )
    drive_color((0.12, 1, 0.19))
    for x, y in [(0.194, 0.65), (0.629, 0.728)]:
        flare(s, x, y, 0.22, 0.18, 33, (0.4, 3, 0.6), 25)
    hull.sun(s, "Key", (1, -1, 1), 7, (1, 0.79, 0.71))
    hull.sun(s, "Rim", (-1, -0.22, 0.4), 6, (0.65, 0.61, 1))


def intercept(s):
    sky(
        s,
        61,
        (0.46, 0.32, 0.86, 0.95, (0.012, 0.28, 0.137)),
        base=(0.014, 0.24, 0.068),
        stars=0,
    )
    distant = ship(
        s, "bora_destroyer", 0.28, 0.41, 0.63, (16, 3, 7), -68, (0.1, 0.44, 0.23), 56
    )
    Yard.windows({m for obj in distant for m in obj.data.materials}, 0.27, 0.61)
    haze(s, 25, (0.019, 0.47, 0.18), 0.54)
    ship(
        s,
        "galspan_destroyer",
        0.75,
        0.055,
        1.12,
        (-15, -3, 8),
        -17,
        (0.37, 0.59, 0.37),
        -4,
    )
    yard = Yard(s)
    yard.drum(162, 138, -20, 18, 27, POD)
    for x in (104, 117):
        yard.bridge(
            (x, 97 - (x - 104) * 0.6, -22), (x + 48, 122 - (x - 104) * 0.6, -22), 3, 5
        )
    for x, y, w, d in [
        (0.675, 0.64, 0.282, -18),
        (0.514, 0.91, 0.115, 0),
        (0.117, 0.27, 0.082, 6),
    ]:
        ship(s, "battleaxe", x, y, w, (-18, 11, 10), 8, (1.48, 0.32, 0.16), d, bank=84)
        for dy in (-0.50, 0.50):
            flare(s, x + w * 0.6, y + w * dy, w * 1.68, w * 0.25, 4, (1.7, 8, 3), -38)
            flare(s, x + w * 0.255, y + w * dy, w * 0.47, w * 0.32, 4, (5, 11, 6), -39)
    flare(s, 0.948, 0.389, 0.44, 0.026, -1, (15, 6, 0.7))
    drive_color((0.12, 1, 0.31))
    yard.finish()
    grade(s, (0.88, 1, 0.83), (0.006, 0.029, 0.013))


def cassitor(s, close):
    sky(s, 51, base=(0.095, 0.012, 1.31) if close else (0.023, 0.026, 0.204), stars=0)
    yard = Yard(s)
    center = (112, 121, -13) if close else (150, 63, -13)
    paths = (
        [
            [(1, 113), (112, 121), (122, 73), (155, 20), (102, 25), (12, 125)],
            [(112, 121), (270, 156)],
            [(112, 121), (106, 179)],
            [(112, 121), (227, 100)],
        ]
        if close
        else [
            [(5, 92), (150, 63), (255, 39)],
            [(54, 14), (150, 63), (265, 134)],
            [(35, 94), (60, 184)],
            [(73, 10), (92, 179)],
        ]
    )
    for path in paths:
        for a, b in zip(path, path[1:]):
            yard.bridge((*a, 0), (*b, 0), 13 if center[:2] in (a, b) else 10, 6)
    x, y, d = center
    yard.drum(
        x,
        y,
        d,
        26,
        0,
        [
            (-1, -0.5, 0.47, 0.95, 0),
            (-0.5, 0.5, 0.95, 0.95, 0),
            (0.5, 1, 0.95, 0.47, 0),
        ],
        8,
    )
    for sign in (-1, 1):
        flare(s, x / 256, 1 - (y + sign * 18) / 161, 0.056, 0.047, 0, (5, 3, 5))
    sites = (
        [(0.864, 0.399, 0.52), (0.136, 0.844, 0.34), (0.78, 1.1, 0.62)]
        if close
        else [
            (0.277, 0.84, 0.41),
            (0.071, 0.442, 0.385),
            (0.987, 0.759, 0.29),
            (0.993, 0.168, 0.29),
            (0.408, -0.117, 0.58),
        ]
    )
    for i, (x, y, w) in enumerate(sites):
        meshes = ship(
            s,
            "bora_station" if close and i == 0 else "cargo_crate",
            x,
            y,
            w,
            (-7, -15, 8),
            -8,
            SLATE,
            15 + i * 9,
        )
        yard.windows({m for obj in meshes for m in obj.data.materials}, 6.4, 1.9)
    yard.finish()
    grade(
        s, (0.29, 0.29, 0.72), (0.057, 0.01, 0.274) if close else (0.012, 0.014, 0.061)
    )


# Route, seed, phosphor, dark level and elliptical clouds (x, y, radii, angle, sRGB).
ROUTES = {
    "JOBBOR07": (
        "B/H-003-003",
        37,
        "ffda92",
        "05030d",
        [
            (38, 68, 65, 34, 35, "46399d"),
            (201, 57, 69, 34, 40, "5754a4"),
            (102, 135, 79, 26, -13, "473685"),
            (103, 77, 95, 64, 52, "e55b00"),
            (148, 106, 61, 54, 0, "ef5200"),
            (129, 77, 48, 36, 0, "fda100"),
        ],
    ),
    "JOBBOR08": (
        "B/R-008-001",
        38,
        "ffdf9a",
        "190608",
        [
            (119, 87, 106, 93, 0, "fa2607"),
            (148, 81, 83, 73, -20, "f44906"),
            (151, 99, 57, 53, 21, "ffdb00"),
            (151, 103, 5, 6, 0, "ffefba"),
        ],
    ),
    "JOBBOR09": (
        "B/F-003-001",
        39,
        "cbe1ff",
        "03061d",
        [
            (121, 89, 114, 48, -23, "092f8c"),
            (198, 35, 97, 46, 41, "2d3996"),
            (186, 117, 28, 68, 26, "93134c"),
            (174, 58, 40, 48, -35, "506abb"),
            (222, 66, 23, 30, 32, "cac3db"),
        ],
    ),
    "JOBDIS08": (
        "R/G-008-006",
        48,
        "fff7be",
        "011b0b",
        [
            (164, 75, 96, 99, 0, "17592c"),
            (43, 108, 78, 108, -28, "8d5305"),
            (111, 73, 67, 86, -42, "217562"),
            (105, 114, 42, 96, -49, "846114"),
            (201, 94, 36, 49, 0, "2d6862"),
        ],
    ),
    "JOBDIS09": (
        "R/T-008-006",
        49,
        "fff6a4",
        "1d1002",
        [
            (28, 120, 158, 75, 30, "9b9e00"),
            (137, 137, 109, 49, 12, "848200"),
            (259, 8, 72, 25, 48, "844101"),
        ],
    ),
    "JOBDIS10": (
        "R/B-001-008",
        50,
        "ffdf9a",
        "340d00",
        [
            (21, 27, 101, 20, -43, "b95206"),
            (131, 85, 154, 34, -42, "ac5b00"),
            (127, 88, 72, 19, -47, "efa945"),
            (188, 161, 106, 35, -29, "7e3107"),
            (40, 147, 99, 31, -41, "984001"),
        ],
    ),
    "JOBFRN24": (
        "F/H-001-006",
        64,
        "ffe2ae",
        "100502",
        [
            (159, 79, 107, 108, 0, "ac3d04"),
            (58, 30, 49, 40, 0, "452264"),
            (103, 97, 75, 63, 0, "ae510a"),
            (111, 92, 24, 35, 21, "ffe549"),
            (227, 79, 44, 80, 34, "b65e16"),
        ],
    ),
    "JOBFRN25": (
        "F/G-001-002",
        65,
        "f6ffdd",
        "000404",
        [
            (116, 83, 133, 40, 21, "043845"),
            (189, 75, 94, 29, 22, "584583"),
            (142, 47, 190, 20, 22, "c89a93"),
            (137, 30, 151, 28, 22, "ff892b"),
            (166, 27, 132, 28, 21, "ff6517"),
        ],
    ),
    "JOBFRN26": (
        "F/T-002-006",
        66,
        "fff5af",
        "0b0700",
        [
            (51, 115, 89, 34, -40, "f6d307"),
            (69, 135, 93, 42, 32, "969300"),
            (210, 40, 114, 34, -39, "864900"),
            (227, 150, 92, 28, -15, "854500"),
        ],
    ),
}

# Stroke paths in tenths of a character cell. Each pair of digits is a pen vertex.
GLYPHS = {
    "0": "107081887919080110",
    "1": "314049",
    "2": "01107081837415060989",
    "3": "107081837444 7485887919",
    "6": "7010010819798885741404",
    "8": "107081837414030110 1405081979888574",
    "B": "00097988857404 7483817000",
    "H": "0009 8089 0484",
    "R": "0900708183741404 3489",
    "G": "701001081979888444",
    "F": "090080 0464",
    "T": "0080 4049",
    "/": "0970",
    "-": "2464",
}


def field(seed, x, y):
    """Warped octave noise, evaluated directly at display resolution."""
    rng = np.random.default_rng(seed)

    def noise(a, b, period):
        grid = np.pad(
            rng.standard_normal((191, 191), dtype=np.float32), (0, 2), mode="wrap"
        )
        v, u = np.modf(np.remainder(a / period, 191))
        w, t = np.modf(np.remainder(b / period, 191))
        u, t = u.astype(int), t.astype(int)
        v = v * v * (3 - 2 * v)
        w = w * w * (3 - 2 * w)
        return ((1 - v) * grid[t, u] + v * grid[t, u + 1]) * (1 - w) + (
            (1 - v) * grid[t + 1, u] + v * grid[t + 1, u + 1]
        ) * w

    a = x + 11 * noise(x, y, 44) + 3 * noise(x, y, 14)
    b = y + 11 * noise(x, y, 35) + 3 * noise(x, y, 11)
    return sum(0.64**i * noise(a, b, 39 / 2**i) for i in range(8))


def display(s, rgb):
    """An emissive navigation screen. Keep the display transfer independent of Filmic."""
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0
    s.world = bpy.data.worlds.new("Phosphor")
    g = celestial.Shader(s.world)
    h, w = rgb.shape[:2]
    im = bpy.data.images.new("Signal", w, h, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = rgb[::-1]
    im.pixels.foreach_set(rgba.ravel())
    tex = g.node("TexImage")
    tex.image = im
    tex.extension = "EXTEND"
    g.wire(tex.inputs["Vector"], g.node("TexCoord").outputs["Window"])
    g.wire(g.node("OutputWorld").inputs[0], g.glow(tex.outputs[0]))


def label(x, y, text):
    ink = np.full_like(x, 100)
    for i, c in enumerate(text):
        a = (x - 3 - i * 11.3 + 0.081 * (y - 8)) / 0.74
        b = (y - 3) / 1.1
        for path in GLYPHS[c].split():
            points = [(int(p), int(q)) for p, q in zip(path[::2], path[1::2])]
            for (u, v), (r, t) in zip(points, points[1:]):
                dx, dy = r - u, t - v
                k = np.clip(((a - u) * dx + (b - v) * dy) / (dx**2 + dy**2), 0, 1)
                ink = np.minimum(
                    ink, ((a - u - dx * k) * 0.74) ** 2 + ((b - v - dy * k) * 1.1) ** 2
                )
    return 1.34 * np.exp(-ink / 0.32) + 0.095 * np.exp(-ink / 5)


def screen(s, name):
    x, y = np.meshgrid(
        (np.arange(1280, dtype=np.float32) + 0.5) / 5,
        (np.arange(805, dtype=np.float32) + 0.5) / 5,
    )
    if name == "JOBFOG":
        mist = field(75, x, y)
        density = np.clip(0.81 - x / 334 + 0.185 * mist, 0.07, 1.15)
        display(
            s,
            np.array(hull.linear("005c29"))
            + density[:, :, None] * hull.linear("008952"),
        )
        return
    text, seed, tint, base, clouds = ROUTES[name]
    gas = field(seed, x, y)
    rgb = np.full((*x.shape, 3), hull.linear(base), dtype=np.float32)
    strength = 0.58 if seed == 64 else 0.36 if seed in (37, 39, 48) else 0.15
    for cx, cy, rx, ry, angle, color in clouds:
        sn, cs = np.sin(radians(angle)), np.cos(radians(angle))
        u, v = x - cx, y - cy
        distance = ((cs * u + sn * v) / rx) ** 2 + ((sn * u - cs * v) / ry) ** 2
        cloud = np.exp(-1.76 * distance + gas * strength)
        if seed == 37 and color in ("e55b00", "ef5200", "fda100"):
            rgb *= 1 - 0.77 * np.minimum(1, cloud[:, :, None])
        rgb += cloud[:, :, None] * hull.linear(color)
    rgb = rgb / (1 + rgb * 0.43)
    u, v = x - 128.5, y - 93
    radius = np.hypot(u, v)
    bearing = np.abs(np.arctan2(u, -v))
    angle = np.minimum(bearing, np.abs(bearing - radians(111)))
    # The three shields taper to clipped corners around the central aperture.
    edge = np.maximum(
        np.abs(radius - 65) - 5.1,
        angle * 65 - 25 - 0.27 * (radius - 65) + 0.9 * np.maximum(radius - 68, 0),
    )

    def glow(d, width):
        return np.exp(-((np.maximum(d, 0) / width) ** 2))

    ring = np.abs(radius - 51)
    light = 0.54 * glow(ring, 2.1) + 0.29 * glow(ring, 4.1) + 0.107 * glow(ring, 9)
    light += 0.49 * glow(edge, 1.9) + 0.33 * glow(edge, 4.5) + 0.26 * glow(edge, 12)
    light += 0.36 * glow(np.maximum(np.abs(radius - 56) - 0.38, angle * 56 - 22), 0.77)
    rgb += light[:, :, None] * hull.linear(tint) * (0.49 if seed == 65 else 0.62)
    rgb[:110, :615] += label(x[:110, :615], y[:110, :615], text)[:, :, None]
    # One pair of scanlines every two original texels, with a soft phosphor shoulder.
    rgb = np.minimum(rgb, 1.26) * (0.65 + 0.35 * np.cos(pi * (y - 0.5)))[:, :, None]
    display(s, rgb)


def arena(s):
    """Fenris medal, with a machined rim, folded chevron and illuminated type."""
    sky(s, 1, base=(0, 0, 0), stars=0)
    yard = Yard(s)
    center, span = celestial.plane(s, 0.505, 0.505, 4)
    bpy.ops.mesh.primitive_torus_add(
        major_radius=span * 0.326,
        minor_radius=span * 0.018,
        major_segments=160,
        minor_segments=12,
        location=center,
    )
    medal = bpy.context.object
    medal.rotation_mode = "QUATERNION"
    medal.rotation_quaternion = (
        Vector((0.32, -0.698, 0.64)).normalized().to_track_quat("Z", "Y")
    )
    medal.data.materials.append(yard.steel)

    def face(poly, d, material):
        mesh = bpy.data.meshes.new("Facet")
        mesh.from_pydata(
            [yard.point(x, y, d) for x, y in poly],
            [],
            [list(reversed(range(len(poly))))],
        )
        mesh.materials.append(material)
        stage.item("Inlay", mesh, s.collection)

    a, b, c = (102, 15), (196, 130), (74, 118)
    ridge = (144, 74)
    for p, q, r, mat in [
        (a, (151, 58), ridge, yard.steel),
        (a, ridge, (130, 67), yard.dark),
        (b, (151, 58), ridge, yard.trim),
        (b, ridge, (153, 83), yard.dark),
        (c, (130, 67), ridge, yard.steel),
        (c, ridge, (138, 81), yard.dark),
    ]:
        face((p, q, r), -13, mat)
    yard.finish()
    grade(s, (0.56, 0.77, 1.07), (0, 0, 0))
    for w, h, color in [
        (1.42, 0.164, (0.014, 0.04, 1)),
        (0.83, 0.24, (0.43, 2.4, 4)),
        (1.49, 0.061, (0.65, 1.2, 1.8)),
    ]:
        flare(s, 0.498, 0.598, w, h, 0, color, -18)

    def luminous(name, color, strength):
        mat = bpy.data.materials.new(name)
        g = celestial.Shader(mat)
        g.wire(g.node("OutputMaterial").inputs[0], g.glow((*color, 1), strength))
        return mat

    white = luminous("Pearl", (1.5, 1.15, 0.89), 9)
    gold = luminous("Citrine", (1.4, 0.78, 0.002), 4)

    def caption(line, left, top, width, height, mat):
        bpy.ops.object.text_add(rotation=(pi / 2, 0, 0))
        obj = bpy.context.object
        obj.data.body = line
        obj.data.space_character = 2.18
        obj.data.offset = .009
        obj.data.materials.append(mat)
        bpy.context.view_layer.update()
        bounds = np.array(obj.bound_box)
        x, y, _ = bounds.min(axis=0)
        dx, dy, _ = np.ptp(bounds, axis=0)
        unit = celestial.plane(s, 0, 0, -26)[1] / 256
        obj.scale = (unit * width / dx, unit * height / dy, 1)
        obj.location = yard.point(
            left - x * width / dx, top + height + y * height / dy, -26
        )

    caption("THE FENRIS", 72, 42, 117, 8, white)
    caption("CONGRATULATIONS", 19, 86, 218, 19, gold)
    # Custom slab capitals. Separate strokes preserve the open counters.
    letters = {
        "A": [
            [
                (0, 17),
                (4, 14),
                (12, 2),
                (8, 0),
                (27, 0),
                (24, 2),
                (31, 14),
                (36, 17),
                (18, 17),
                (22, 15),
                (16, 5),
                (11, 15),
                (15, 17),
            ],
            [(10, 10), (24, 10), (24, 13), (10, 13)],
        ],
        "R": [
            [
                (0, 0),
                (24, 0),
                (30, 2),
                (32, 5),
                (30, 8),
                (25, 10),
                (16, 10),
                (16, 7),
                (22, 7),
                (23, 5),
                (21, 3),
                (14, 3),
                (14, 14),
                (19, 17),
                (0, 17),
                (5, 14),
                (5, 3),
            ],
            [(13, 7), (25, 7), (32, 15), (35, 17), (23, 17), (17, 10), (13, 10)],
        ],
        "E": [
            [
                (0, 0),
                (33, 0),
                (33, 6),
                (27, 3),
                (14, 3),
                (14, 7),
                (20, 7),
                (25, 5),
                (25, 12),
                (20, 10),
                (14, 10),
                (14, 14),
                (27, 14),
                (34, 10),
                (34, 17),
                (0, 17),
                (5, 14),
                (5, 3),
            ]
        ],
        "N": [
            [
                (0, 0),
                (14, 0),
                (25, 10),
                (25, 3),
                (20, 0),
                (36, 0),
                (31, 3),
                (31, 17),
                (21, 17),
                (11, 8),
                (11, 14),
                (16, 17),
                (0, 17),
                (5, 14),
                (5, 3),
            ]
        ],
    }
    for char, left in zip("ARENA", (13, 61, 110, 158, 205)):
        for i, poly in enumerate(letters[char]):
            face([(left + x, 56 + y) for x, y in poly], -27 - i * 0.02, white)


SCENES = {
    "JOBCNGRT": arena,
    "JOBB09": drydock,
    "JOBBC03B": refinery,
    "JOBBC03C": gunship,
    "JOBBC03D": relay,
    "JOBBC07": intercept,
    "JOBCASS": lambda s: cassitor(s, True),
    "JOBCASSB": lambda s: cassitor(s, False),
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
    if stem in ROUTES or stem == "JOBFOG":
        screen(scene, stem)
    else:
        SCENES[stem](scene)

    output = (PROOFS if proof else OUTPUT) / (stem.lower() + ".png")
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
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    for name in args.names or [*SCENES, *ROUTES, "JOBFOG"]:
        render(name, args.proof)

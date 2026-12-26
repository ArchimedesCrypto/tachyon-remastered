"""Author the original Kite 07 forward cabin. Run only in a clean background Blender.

Shapes are traced in the 640 by 480 flight view and cast onto sloping planes in
metres. Each part keeps its place in the frame and still has real depth.
"""

from math import cos, pi, sin
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector

FOCAL = 686.21
# One layout pixel at a metre. Thickness, bevels and lifts use this unit.
PIXEL = 1 / FOCAL
# Visible layout width and full raster of each aspect. Both share 4.5 pixels per unit.
ASPECTS = {"4:3": (640, 2880, 2160), "16:9": (640 * 4 / 3, 3840, 2160)}
COLORS = {}
GROUPS = {}
PARENT = None


def place(name, data):
    obj = bpy.data.objects.new(name, data)
    PARENT.objects.link(obj)
    return obj


def collection(name):
    global PARENT
    if name not in GROUPS:
        group = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(group)
        GROUPS[name] = group
    PARENT = GROUPS[name]


def lamp(name, color, power):
    """An indicator cap. Its glow stays on the cap and its immediate socket."""
    mat = bpy.data.materials.new(name)
    COLORS[name] = mat
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*(c * 0.025 for c in color), 1)
    shader.inputs["Roughness"].default_value = 0.45
    shader.inputs["Specular"].default_value = 0.12
    shader.inputs["Emission"].default_value = (*color, 1)
    shader.inputs["Emission Strength"].default_value = power


def finish(name, color, metal, rough, grime=0.5, wear=0.5):
    """Old service metal with stains, soot in the corners and bare, rubbed edges."""
    mat = bpy.data.materials.new(name)
    COLORS[name] = mat
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodes, connect = mat.node_tree.nodes, mat.node_tree.links.new
    shader = nodes.get("Principled BSDF")
    shader.inputs["Specular"].default_value = 0.5 if wear else 0.16
    coords = nodes.new("ShaderNodeTexCoord")

    def noise(scale, detail, stretch=(1, 1, 1), rough=0.66):
        mapping = nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = stretch
        connect(coords.outputs["Object"], mapping.inputs[0])
        node = nodes.new("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = rough
        connect(mapping.outputs[0], node.inputs["Vector"])
        return node.outputs["Fac"]

    def shaped(value, low, high, start=0.0, end=1.0):
        node = nodes.new("ShaderNodeValToRGB")
        for item, at, level in zip(node.color_ramp.elements, (low, high), (start, end)):
            item.position = at
            item.color = (level, level, level, 1)
        connect(value, node.inputs[0])
        return node.outputs[0]

    def mix(kind, amount, a, b):
        node = nodes.new("ShaderNodeMixRGB")
        node.blend_type = kind
        for slot, value in zip(("Fac", "Color1", "Color2"), (amount, a, b)):
            if isinstance(value, (int, float)):
                node.inputs[slot].default_value = value
            elif isinstance(value, tuple):
                node.inputs[slot].default_value = (*value, 1)
            else:
                connect(value, node.inputs[slot])
        return node.outputs[0]

    # Neighboring plates came from different batches.
    batch = nodes.new("ShaderNodeObjectInfo")
    tone = mix("MULTIPLY", 1.0, color, shaped(batch.outputs["Random"], 0, 1, 0.84, 1.0))
    broad = shaped(noise(17, 8, rough=0.7), 0.3, 0.72, 1 - 0.6 * grime, 1.0)
    tone = mix("MULTIPLY", 1.0, tone, broad)
    tone = mix("MULTIPLY", grime, tone, shaped(noise(150, 9, rough=0.8), 0.36, 0.66, 0.4, 1.0))
    streak = shaped(noise(70, 7, (2.4, 0.16, 2.4), 0.72), 0.5, 0.68, 0, 0.75 * grime)
    tone = mix("MULTIPLY", streak, tone, (0.36, 0.31, 0.27))
    corner = nodes.new("ShaderNodeAmbientOcclusion")
    corner.samples = 6
    corner.inputs["Distance"].default_value = 0.014
    tone = mix("MULTIPLY", min(1.0, grime + 0.3), tone, shaped(corner.outputs["AO"], 0.3, 0.95, 0.16, 1.0))
    shine = shaped(noise(39, 7, rough=0.74), 0.27, 0.73, rough * 0.72, min(1.0, rough * 1.42))
    shell = (metal,) * 3
    if wear:
        # A rounded normal differs from the true face only beside an edge.
        soft = nodes.new("ShaderNodeBevel")
        soft.samples = 6
        soft.inputs["Radius"].default_value = 0.0013
        face = nodes.new("ShaderNodeNewGeometry")
        same = nodes.new("ShaderNodeVectorMath")
        same.operation = "DOT_PRODUCT"
        connect(soft.outputs[0], same.inputs[0])
        connect(face.outputs["Normal"], same.inputs[1])
        rubbed = mix(
            "MULTIPLY",
            1.0,
            shaped(same.outputs["Value"], 0.86, 0.985, 1, 0),
            shaped(noise(112, 8, rough=0.78), 0.4, 0.6),
        )
        # Fine scores across the faces, always sparse.
        score = shaped(noise(31, 9, (0.7, 6.5, 6.5), 0.82), 0.63, 0.67, 0, 0.5)
        bare = mix("MULTIPLY", 1.0, mix("LIGHTEN", 1.0, rubbed, score), (wear,) * 3)
        tone = mix("MIX", bare, tone, tuple(0.12 + 0.72 * c for c in color))
        shine = mix("MIX", bare, shine, (0.32,) * 3)
        shell = mix("MIX", bare, shell, (0.86,) * 3)
    for slot, value in (("Metallic", shell), ("Roughness", shine), ("Base Color", tone)):
        if isinstance(value, tuple):
            shader.inputs[slot].default_value = value[0]
        else:
            connect(value, shader.inputs[slot])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.17
    bump.inputs["Distance"].default_value = 0.0005
    connect(mix("MIX", 0.45, noise(140, 6), noise(870, 3)), bump.inputs["Height"])
    connect(bump.outputs[0], shader.inputs["Normal"])


def palette():
    """Dark, neutral metals shared by both cabins."""
    finish("Slate", (0.066, 0.066, 0.073), 0.55, 0.42, 0.6, 0.55)
    finish("Gunmetal", (0.105, 0.104, 0.108), 0.68, 0.40, 0.65, 0.65)
    finish("Charcoal", (0.027, 0.027, 0.031), 0.35, 0.48, 0.5, 0.4)
    finish("Raw steel", (0.29, 0.285, 0.275), 0.82, 0.34, 0.6, 0.5)
    finish("Seal", (0.008, 0.008, 0.010), 0.02, 0.62, 0.2, 0)
    finish("Well", (0.0035, 0.0035, 0.0045), 0.05, 0.55, 0, 0)
    lamp("Red low", (0.36, 0.008, 0.004), 0.05)
    lamp("Red", (0.66, 0.012, 0.006), 0.09)
    lamp("Red high", (0.92, 0.035, 0.012), 0.16)
    lamp("Amber", (0.92, 0.36, 0.045), 0.55)
    lamp("Amber low", (0.62, 0.17, 0.015), 0.16)
    lamp("Blue low", (0.06, 0.12, 0.30), 0.22)


def point(x, y, d):
    # Camera at the pilot's eye looking down -Z. Coordinates become actual metres.
    return ((x - 320) * d / FOCAL, (240 - y) * d / FOCAL, -d)


class Plane:
    """A flat surface seen by the pilot. Lift moves a trace off it toward the eye."""

    def __init__(self, a, b, c):
        a, b, c = (Vector(point(*p)) for p in (a, b, c))
        self.origin = a
        self.normal = (b - a).cross(c - a).normalized()
        if self.normal.dot(a) > 0:
            self.normal.negate()

    def at(self, x, y, lift=0.0):
        ray = Vector(point(x, y, 1))
        base = self.origin + self.normal * lift * PIXEL
        scale = self.normal.dot(base) / self.normal.dot(ray)
        if not 0 < scale < 20:
            raise ValueError(f"({x}, {y}) looks past the surface")
        return ray * scale


def facing(d):
    return Plane((320, 240, d), (420, 240, d), (320, 340, d))


def bevel(obj, width, segments=3):
    if width:
        edge = obj.modifiers.new("Rolled edges", "BEVEL")
        edge.width = width * PIXEL
        edge.segments = segments
        edge.limit_method = "ANGLE"
        edge.angle_limit = 0.45
        edge.harden_normals = True
        obj.data.use_auto_smooth = True
        obj.modifiers.new("Surface normals", "WEIGHTED_NORMAL").keep_sharp = True
    return obj


def mesh(name, material, points, faces, width=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(p) for p in points], [], faces)
    data.materials.append(COLORS[material])
    if data.validate(verbose=True):
        raise ValueError("Invalid cockpit component " + name)
    data.update()
    return bevel(place(name, data), width)


def loft(name, material, rings, width=0, closed=False):
    """Skin a run of equal, ordered rings and cap its two ends."""
    n = len(rings[0])
    points = [p for ring in rings for p in ring]
    faces = []
    for i in range(len(rings) if closed else len(rings) - 1):
        a, b = i * n, (i + 1) % len(rings) * n
        faces += [[a + j, a + (j + 1) % n, b + (j + 1) % n, b + j] for j in range(n)]
    if not closed:
        faces += [list(reversed(range(n))), list(range(len(points) - n, len(points)))]
    # Face the skin outward for the bevel and the edge wear.
    middle = sum((Vector(p) for p in points), Vector()) / len(points)
    volume = 0.0
    for face in faces:
        a = Vector(points[face[0]]) - middle
        for i in range(1, len(face) - 1):
            b, c = (Vector(points[k]) - middle for k in face[i : i + 2])
            volume += a.dot(b.cross(c))
    if volume < 0:
        faces = [list(reversed(face)) for face in faces]
    return mesh(name, material, points, faces, width)


def slab(name, material, plane, outline, thick=2.0, width=0.4, lift=0.0):
    """Extrude a traced outline away from the pilot."""
    front = [plane.at(x, y, lift) for x, y in outline]
    back = [p - plane.normal * thick * PIXEL for p in front]
    return loft(name, material, [front, back], width)


def frame(name, material, plane, outer, inner, thick=2.0, width=0.4, lift=0.0):
    """A plate with one opening. Both outlines need the same number of corners."""
    drop = plane.normal * thick * PIXEL
    rings = []
    for a, b in zip(outer, inner):
        a, b = plane.at(*a, lift), plane.at(*b, lift)
        rings.append([a, b, b - drop, a - drop])
    return loft(name, material, rings, width, True)


def tube(name, material, path, radius):
    """A rail or cable through positions in metres. The radius is in layout pixels."""
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius * PIXEL
    data.bevel_resolution = 4
    data.fill_mode = "FULL"
    data.use_fill_caps = True
    section = data.splines.new("POLY")
    section.points.add(len(path) - 1)
    for item, p in zip(section.points, path):
        item.co = (*p, 1)
    data.materials.append(COLORS[material])
    return place(name, data)


def curve(points, steps=8):
    """Pass a Catmull-Rom spline through every control point."""
    ends = [points[0], *points, points[-1]]
    result = []
    for i in range(len(points) - 1):
        a, b, c, d = ends[i : i + 4]
        for j in range(steps):
            t = j / steps
            result.append(
                tuple(
                    0.5
                    * (
                        2 * q
                        + (r - p) * t
                        + (2 * p - 5 * q + 4 * r - s) * t * t
                        + (3 * q - p - 3 * r + s) * t**3
                    )
                    for p, q, r, s in zip(a, b, c, d)
                )
            )
    return [*result, tuple(points[-1])]


def cut(x, y, w, h, c):
    c = min(c, w * 0.38, h * 0.38)
    return [
        (x + c, y),
        (x + w - c, y),
        (x + w, y + c),
        (x + w, y + h - c),
        (x + w - c, y + h),
        (x + c, y + h),
        (x, y + h - c),
        (x, y + c),
    ]


def oval(x, y, rx, ry, n=72):
    return [(x + rx * cos(2 * pi * i / n), y + ry * sin(2 * pi * i / n)) for i in range(n)]


def quad(corners, s0, t0, s1, t1):
    """Part of a four-sided trace, given clockwise from its top left corner."""

    def inside(s, t):
        a, b, c, d = corners
        return tuple((a[k] * (1 - s) + b[k] * s) * (1 - t) + (d[k] * (1 - s) + c[k] * s) * t for k in (0, 1))

    return [inside(s0, t0), inside(s1, t0), inside(s1, t1), inside(s0, t1)]


def bolt(plane, x, y, r=1.0, lift=0.0):
    slab("Bolt recess", "Seal", plane, oval(x, y, r * 1.3, r * 1.3, 20), 0.6, 0, lift + 0.12)
    slab("Bolt head", "Gunmetal", plane, oval(x, y, r, r, 16), 1.0, 0.16, lift + 0.42)
    slab("Hex socket", "Well", plane, oval(x, y, r * 0.45, r * 0.45, 6), 0.3, 0, lift + 0.45)


def mirror(outline, side):
    """Trace the port side. Starboard reuses it across the center line."""
    return [(x if side < 0 else 640 - x, y) for x, y in outline]


def visor():
    collection("01  |  Canopy lip")
    plane = Plane((320, 32, 1.02), (420, 32, 1.02), (320, -10, 0.90))
    slab("Visor core", "Seal", plane, [(160, -12), (480, -12), (407, 32), (233, 32)], 16, 0.8, -1.6)
    slab("Visor lip", "Charcoal", plane, [(166, -12), (474, -12), (405.5, 31), (234.5, 31)], 5, 1.4, -0.4)
    slab("Center panel", "Slate", plane, [(248, -10), (392, -10), (392, 25.4), (248, 25.4)], 3, 0.7, 1.0)
    for side in (-1, 1):
        slab(
            "Folded cheek",
            "Slate",
            plane,
            mirror([(178, -10), (244, -10), (244, 25.4), (235.5, 25.4)], side),
            3,
            0.7,
            0.8,
        )
        for x, foot in ((262, 21), (276, 21), (206, 5), (222, 14)):
            slab(
                "Stiffening rib",
                "Charcoal",
                plane,
                mirror(cut(x, -10, 2.6, foot + 10, 0.8), side),
                3,
                0.5,
                2.3,
            )
        slab("Hinge pad", "Charcoal", plane, mirror(cut(286, 14.5, 18, 7.4, 1.6), side), 2, 0.5, 1.9)
        for x, y in ((253, 21.6), (239.6, 21.6), (290, 18.2), (300, 18.2)):
            bolt(plane, *mirror([(x, y)], side)[0], 0.82, 1.0 if x < 285 else 1.9)
    slab("Latch slot", "Well", plane, cut(307, 15.6, 26, 5, 1.2), 2, 0.2, 1.15)
    slab("Latch bar", "Gunmetal", plane, cut(309.5, 16.9, 21, 2.3, 0.7), 1.4, 0.35, 1.9)


def bay(plane, corners, columns, rows, rng):
    """Backlit toggle caps of uneven width behind a black grid."""
    slab("Toggle bay floor", "Well", plane, corners, 2, 0, 0.35)
    center = [sum(p[k] for p in corners) / 4 for k in (0, 1)]
    rim = [tuple(c + (p - c) * (1 + 3.2 / abs(q - c)) for p, c, q in zip(a, center, a)) for a in corners]
    frame("Toggle bay frame", "Gunmetal", plane, rim, corners, 3.4, 0.45, 2.0)
    for row in range(rows):
        edge, t0, t1 = 0.0, row / rows, (row + 1) / rows
        spans = []
        while edge < columns:
            step = min(columns - edge, rng.choice((1, 1, 1, 1.5, 2)))
            spans.append((edge / columns, (edge + step) / columns))
            edge += step
        for s0, s1 in spans:
            tone = rng.choice(("Red low",) * 4 + ("Red",) * 4 + ("Red high",) + ("Charcoal",) * 5)
            if rng.random() < 0.05:
                tone = "Amber low"
            pad = 0.022
            slab(
                "Toggle cap",
                tone,
                plane,
                quad(corners, s0 + pad, t0 + pad * 0.8, s1 - pad, t1 - pad * 0.8),
                1.8,
                0.22,
                1.3 + 0.5 * rng.random(),
            )


def knob(plane, x, y, r):
    slab("Knob collar", "Seal", plane, oval(x, y, r * 1.24, r * 1.14, 32), 1.2, 0, 0.35)
    slab("Knob skirt", "Slate", plane, oval(x, y, r, r * 0.92, 32), 2.8, 0.35, 2.4)
    teeth = [
        (x + r * k * cos(pi * i / 14), y - 0.7 + 0.92 * r * k * sin(pi * i / 14))
        for i in range(28)
        for k in (0.80 if i % 2 else 0.71,)
    ]
    slab("Knurled grip", "Charcoal", plane, teeth, 4.4, 0.2, 6.4)
    slab("Knob pointer", "Raw steel", plane, cut(x - 0.35, y - r * 0.66, 0.7, r * 0.42, 0.1), 0.5, 0, 6.7)


def console():
    rng = Random(7)
    collection("02  |  Center console")
    # The dash leans back under a short arched hood.
    dash = Plane((320, 366, 1.12), (420, 366, 1.12), (320, 480, 0.93))
    outline = [(183, 418), (243, 385), (268, 369), (372, 369), (397, 385), (457, 418), (437, 500), (203, 500)]
    slab("Console tub", "Charcoal", dash, outline, 34, 2.2, -2)
    face = [(189, 420), (246, 389), (270, 373), (370, 373), (394, 389), (451, 420), (432, 498), (208, 498)]
    slab("Dash face", "Slate", dash, face, 5, 1.1, 0)
    rim = [(183, 418), (243, 385), (268, 369), (372, 369), (397, 385), (457, 418), (437, 499), (203, 499)]
    frame("Dash rim", "Gunmetal", dash, rim, face, 6, 0.8, 1.3)

    # Arched glare shield over the narrow annunciator slot.
    spine = [(257, 387), (263, 375), (275, 364.5), (296, 356.6), (320, 354)]
    outer = curve([*spine, *[(640 - x, y) for x, y in reversed(spine[:-1])]], 7)
    spine = [(263, 389), (268.5, 378.5), (279, 369.6), (298, 362.6), (320, 360.4)]
    inner = curve([*spine, *[(640 - x, y) for x, y in reversed(spine[:-1])]], 7)
    brow = facing(1.03)
    rear = facing(1.24)
    rings = []
    for a, b in zip(outer, inner):
        rings.append([brow.at(*a), brow.at(*b), rear.at(b[0], b[1] + 1), rear.at(a[0], a[1] + 1)])
    loft("Glare shield", "Charcoal", rings, 0.9)
    tube("Rubbed brow", "Gunmetal", [facing(1.028).at(x, y + 0.7) for x, y in outer], 0.62)
    slab("Hood throat", "Well", facing(1.09), [*inner, (377, 392), (263, 392)], 2, 0)
    slot = facing(1.065)
    slab("Annunciator", "Charcoal", slot, cut(282, 366.5, 76, 8.6, 2), 3, 0.5)
    for i in range(14):
        tone = ("Amber low", "Blue low", "Blue low", "Red low", "Seal")[rng.randrange(5)]
        slab("Annunciator cell", tone, slot, cut(285 + i * 5.05, 368.6, 3.9, 3.1, 0.4), 1, 0.1, 0.35)

    collection("03  |  Radar cradle")
    x, y = 321.5, 422.5
    for rx, ry, inside, material, lift, thick in (
        (71.5, 49.5, 67.2, "Gunmetal", 3.4, 6),
        (67.4, 46.2, 64.6, "Seal", 2.4, 5),
    ):
        ring = oval(x, y, rx, ry)
        hole = oval(x, y, inside, inside * (43.6 / 64.6))
        frame("Radar bezel", material, dash, ring, hole, thick, 0.7, lift)
    slab("Radar glass", "Well", dash, oval(x, y, 65, 44), 1, 0, 0.7)
    for angle in (28, 62, 118, 152, 208, 242, 298, 332):
        a = angle * pi / 180
        bolt(dash, x + 69.4 * cos(a), y + 47.8 * sin(a), 0.72, 3.4)

    collection("04  |  Toggle bays")
    for side in (-1, 1):
        # The game draws its two status emblems over these seats.
        cx = 247.3 if side < 0 else 394.4
        slab("Emblem seat", "Charcoal", dash, oval(cx, 386, 8.4, 7.4, 40), 3, 0.5, 2.2)
        slab("Emblem glass", "Well", dash, oval(cx, 386, 6.7, 5.9, 40), 1, 0, 2.5)
        bay(dash, mirror([(224, 404.5), (249, 404.5), (250.4, 451), (221, 451)], side), 4, 8, rng)
        bay(dash, mirror([(217, 459.5), (247.5, 459.5), (248.5, 478), (214.5, 478)], side), 5, 3, rng)
        shoulder = mirror([(194, 421), (217, 408), (215.4, 432), (198, 440)], side)
        slab("Shoulder cover", "Gunmetal", dash, shoulder, 2.4, 0.6, 1.5)
        for i in range(5):
            y0 = 444 + 5.1 * i
            x0 = 199.4 + (y0 - 444) * 0.12
            slab(
                "Side louver",
                "Seal" if i % 2 else "Charcoal",
                dash,
                mirror([(x0, y0), (214.8, y0 - 3), (214.6, y0 + 0.6), (x0 + 0.4, y0 + 3.4)], side),
                1.6,
                0.3,
                0.9,
            )
        for u, v in ((198.4, 424), (213.6, 414.4), (212.8, 429.4), (200.6, 435.4)):
            bolt(dash, *mirror([(u, v)], side)[0], 0.78, 1.5)
        for u, v in ((228, 400.4), (258, 398)):
            bolt(dash, *mirror([(u, v)], side)[0], 0.72, 0)
    collection("05  |  Rotary controls")
    for u, v in ((262, 466.4), (276.6, 472.4), (293, 477)):
        knob(dash, u, v, 5.6)
    # A dull red ring marks the reserve selector.
    u, v = 370, 468
    slab("Selector collar", "Charcoal", dash, oval(u, v, 11.4, 9.8, 48), 2, 0.5, 1.2)
    for i in range(16):
        a0, a1 = (2 * pi * (i + k) / 16 for k in (0.1, 0.9))
        wedge = [
            (u + r * cos(a), v + 0.86 * r * sin(a)) for r, a in ((10, a0), (10, a1), (6.8, a1), (6.8, a0))
        ]
        slab("Selector segment", "Red" if i % 5 else "Red low", dash, wedge, 1.4, 0.2, 2.2)
    knob(dash, u, v, 5)
    for u in (309, 322, 335, 348):
        slab("Rocker well", "Well", dash, cut(u, 473, 8.4, 12, 1), 1, 0, 0.4)
        slab("Rocker", "Charcoal", dash, cut(u + 1, 474.2, 6.4, 10, 0.8), 3, 0.5, 2.4)


def wings(wide=False):
    # The long trim runs past the edge of the picture in both aspects.
    end = -130 if wide else -60
    out = -60 - end
    for side in (-1, 1):
        collection("06  |  Port wing" if side < 0 else "07  |  Starboard wing")
        rng = Random(21 if side < 0 else 34)

        def trace(x, y, d):
            return (x if side < 0 else 640 - x, y, d)

        # A flat ledge runs outside the rail. The working deck falls toward the pilot.
        ledge = Plane(trace(186, 412, 1.19), trace(0, 457, 0.90), trace(166, 426, 1.10))
        deck = Plane(trace(166, 428, 1.115), trace(0, 477, 0.885), trace(204, 480, 0.93))

        def panel(name, material, plane, outline, thick=2, width=0.4, lift=0.0):
            return slab(name, material, plane, mirror(outline, side), thick, width, lift)

        def rail(x, offset=0.0):
            return 474 - 0.2952 * x + offset

        panel(
            "Wing tub",
            "Charcoal",
            ledge,
            [
                (end, 471.5 + 0.2417 * out),
                (0, 457),
                (92, 434),
                (184, 411.4),
                (214, 412),
                (214, 416),
                (178, 421),
                (end, 491.5 + 0.2962 * out),
            ],
            22,
            1.6,
            -1.4,
        )
        cells = [(-58, 14), (18, 66), (70, 118), (122, 176)]
        for a, b in cells:
            # Match the ledge plates to the outside edge and the parallel rail.
            top = [471.5 - 0.2427 * (x + 60) + 1.5 for x in (a, b)]
            panel(
                "Ledge plate",
                "Slate",
                ledge,
                [(a, top[0]), (b, top[1]), (b, rail(b, -2.6)), (a, rail(a, -2.6))],
                2,
                0.55,
                0,
            )
        for x in (12, 68, 120, 172):
            u, v = mirror([(x - 5, 471.5 - 0.2427 * (x + 55) + 3.9)], side)[0]
            bolt(ledge, u, v, 0.72)
        path = [ledge.at(*mirror([(x, rail(x))], side)[0], 1.7) for x in (end, 60, 178)]
        tube("Grab rail", "Raw steel", path, 1.5)
        path = [ledge.at(*mirror([(x, rail(x, 1.9))], side)[0], -0.6) for x in (end, 60, 182)]
        tube("Rail gasket", "Seal", path, 1.5)
        foot = [(end, 494 + 0.3008 * out), (206, 414), (212, 530), (end, 530)]
        panel("Side deck", "Charcoal", deck, foot, 10, 0, -1.2)
        # Lamp channel parallel to the rail.
        a, b = 6, 176
        panel(
            "Lamp channel",
            "Slate",
            deck,
            [(a, rail(a, 4)), (b, rail(b, 4)), (b + 1, rail(b, 15.5)), (a + 2, rail(a, 17))],
            2.4,
            0.5,
            0.3,
        )
        panel(
            "Lamp trough",
            "Well",
            deck,
            [
                (a + 4, rail(a + 4, 7.3)),
                (b - 5, rail(b - 5, 7)),
                (b - 5, rail(b - 5, 12.4)),
                (a + 5, rail(a + 5, 13.4)),
            ],
            1,
            0,
            0.55,
        )
        for i in range(12):
            x = 20 + i * 12.4
            if x > 160:
                break
            lit = i not in (2, 7)
            panel(
                "Deck lamp",
                "Amber" if lit and i % 3 else "Amber low" if lit else "Charcoal",
                deck,
                [
                    (x, rail(x, 8.7)),
                    (x + 7, rail(x + 7, 8.6)),
                    (x + 6.4, rail(x + 6.4, 11.2)),
                    (x - 0.6, rail(x - 0.6, 11.4)),
                ],
                1.2,
                0.3,
                1.3,
            )
        # Service plates continue below the lamps to the foot of the console.
        for j, (a, b) in enumerate(((44, 84), (87, 121), (124, 150), (153, 186))):
            top = [(a, rail(a, 19)), (b, rail(b, 18.6))]
            skew = 0.26
            panel(
                "Service plate",
                "Gunmetal" if j % 2 else "Slate",
                deck,
                [*top, (b + 16 * skew, rail(b, 18.6) + 40), (a + 16 * skew, rail(a, 19) + 40)],
                2,
                0.6,
                0.4,
            )
            for k in range(3 if j % 2 else 2):
                x = a + 6 + k * 9.6
                v = rail(x, 24.6)
                if x + 7.5 > b:
                    break
                panel(
                    "Breaker well",
                    "Well",
                    deck,
                    [(x, v), (x + 7, v - 2), (x + 8.4, v + 6), (x + 1.4, v + 8)],
                    1,
                    0,
                    0.6,
                )
                panel(
                    "Breaker",
                    rng.choice(("Charcoal", "Charcoal", "Red low")),
                    deck,
                    [(x + 1.4, v + 1), (x + 6.2, v - 0.4), (x + 7, v + 4.4), (x + 2.2, v + 5.8)],
                    2.4,
                    0.4,
                    2.6,
                )
            u, v = mirror([(b - 3, rail(b - 3, 22))], side)[0]
            bolt(deck, u, v, 0.8, 0.4)
        # A dark gusset closes the gap beside the console.
        panel(
            "Wing gusset", "Charcoal", facing(1.05), [(191, 424), (199, 424), (210, 500), (196, 500)], 20, 1
        )


def side_pod(side):
    """A switch pod behind the port ledge, wholly outside the 4:3 picture."""
    rng = Random(55 if side < 0 else 89)

    def trace(x, y, d):
        return (x if side < 0 else 640 - x, y, d)

    face = Plane(trace(-6, 480, 1.0), trace(-107, 480, 0.93), trace(-6, 400, 1.07))

    def panel(name, material, outline, thick=2, width=0.4, lift=0.0):
        return slab(name, material, face, mirror(outline, side), thick, width, lift)

    def stud(x, y, r=0.75, lift=0.0):
        bolt(face, *mirror([(x, y)], side)[0], r, lift)

    # The body recedes along the sight lines so its flank never enters the old view.
    shell = [(-7, 505), (-7, 452), (-13, 432), (-31, 407), (-50, 399), (-135, 403), (-135, 505)]
    rear = facing(1.3)
    outline = mirror(shell, side)
    loft("Pod body", "Charcoal", [[face.at(*p, -2) for p in outline], [rear.at(*p) for p in outline]], 1.4)
    inner = [(-12, 503), (-12, 453), (-17.5, 434.5), (-34, 411.5), (-51, 404), (-133, 408), (-133, 503)]
    panel("Pod face", "Slate", inner, 4, 0.8, 0)
    frame("Pod rim", "Gunmetal", face, outline, mirror(inner, side), 5, 0.8, 1.3)
    # The brow tube drops behind the ledge, which hides its foot.
    brow = mirror([(-9, 480), (-9, 451), (-14.6, 432.8), (-32, 409), (-50.4, 401.2), (-135, 405.2)], side)
    tube("Pod brow", "Gunmetal", [face.at(*p, 2.4) for p in brow], 0.9)

    bay(face, mirror([(-64, 413), (-39.5, 413), (-38, 453), (-64, 453)], side), 4, 7, rng)
    # An unlit standby dial. Its glass carries no reading.
    x, y = -87, 428
    for r, hole, material, lift in ((15.4, 13.6, "Gunmetal", 3.2), (13.7, 12.4, "Seal", 2.3)):
        rings = (mirror(oval(x, y, k, k * 0.94), side) for k in (r, hole))
        frame("Standby bezel", material, face, *rings, 5, 0.6, lift)
    panel("Standby glass", "Well", oval(x, y, 12.6, 12), 1, 0, 0.7)
    for i in range(6):
        a = pi * (2 * i + 1) / 6
        stud(x + 14.5 * cos(a), y + 13.6 * sin(a), 0.6, 3.2)

    panel("Shoulder cover", "Gunmetal", [(-32.5, 419), (-20.5, 436.5), (-17, 449), (-32.5, 449)], 2.4, 0.6, 1.5)
    for x, y in ((-30.6, 424.5), (-30.6, 446.8), (-19.8, 446.8)):
        stud(x, y, 0.7, 1.5)
    for i in range(2):
        y = 438 + 4 * i
        panel("Pod louver", "Seal", [(-28, y), (-22, y), (-21.4, y + 1.8), (-28, y + 1.8)], 1, 0.2, 1.75)
    panel("Pod lamp channel", "Charcoal", [(-104, 456.5), (-35, 456.5), (-35, 468), (-104, 468)], 2, 0.5, 0.9)
    panel("Pod lamp trough", "Well", [(-102, 458.4), (-37, 458.4), (-37, 466), (-102, 466)], 1, 0, 1.1)
    for i in range(7):
        x = -100 + i * 9.1
        tone = "Charcoal" if i in (2, 6) else "Amber" if i % 3 else "Amber low"
        panel("Pod lamp", tone, cut(x, 460.4, 6.6, 3.2, 0.4), 1.2, 0.3, 1.8)
    for x, y in ((-106, 411.5), (-67, 409), (-36.4, 416), (-35.4, 454)):
        stud(x, y)


def canopy_quarter(side):
    """The canopy rail that crosses each upper corner of the wide picture."""
    rng = Random(144 if side < 0 else 233)

    def trace(x, y, d):
        return (x if side < 0 else 640 - x, y, d)

    plane = Plane(trace(-40, 32, 1.0), trace(-107, 32, 0.94), trace(-40, -10, 0.89))

    def panel(name, material, outline, thick=2, width=0.4, lift=0.0):
        return slab(name, material, plane, mirror(outline, side), thick, width, lift)

    panel("Quarter core", "Seal", [(-135, -16), (-8, -16), (-60, 27), (-88, 41), (-135, 43)], 16, 0.8, -1.6)
    lip = [(-135, -16), (-11, -16), (-61, 25.5), (-88.5, 39.5), (-135, 41.5)]
    panel("Quarter lip", "Charcoal", lip, 5, 1.2, -0.4)
    panel("Quarter panel", "Slate", [(-68.5, -14), (-22, -14), (-62.5, 19.5), (-68.5, 22.5)], 3, 0.7, 1)
    panel("Quarter panel", "Slate", [(-135, -14), (-71.5, -14), (-71.5, 24), (-90, 33.5), (-135, 35)], 3, 0.7, 1)
    edge = mirror([(-16, -14), (-61.5, 23), (-89.2, 37), (-135, 38.6)], side)
    tube("Canopy rail", "Raw steel", [plane.at(*p, 2.2) for p in edge], 1.1)
    for x, foot in ((-60, 13), (-50, 5), (-40, -3)):
        panel("Quarter rib", "Charcoal", cut(x, -14, 2.6, foot + 14, 0.8), 3, 0.5, 2.3)
    bay(plane, mirror([(-102, 11), (-79, 11), (-79, 22), (-102, 22)], side), 4, 2, rng)
    panel("Quarter latch", "Charcoal", cut(-102, -3, 23, 7, 1.4), 2, 0.5, 1.9)
    panel("Quarter slot", "Well", cut(-99.5, -1.2, 18, 3.2, 0.8), 1, 0.2, 2.1)
    for x, y in ((-104, 29.6), (-91, 30.2), (-75, 22.4), (-75, 7), (-65.4, 16.4)):
        bolt(plane, *mirror([(x, y)], side)[0], 0.82, 1)


def extend():
    """Add the 16:9 wings last, which leaves every earlier part and its finish alone."""
    for side in (-1, 1):
        collection("09  |  Port 16:9 wing" if side < 0 else "10  |  Starboard 16:9 wing")
        trace = ((186, 412, 1.19), (0, 457, 0.90), (166, 426, 1.10))
        ledge = Plane(*((x if side < 0 else 640 - x, y, d) for x, y, d in trace))
        a, b = -128, -62
        top = [473 - 0.2427 * (x + 60) for x in (a, b)]
        low = [471.4 - 0.2952 * x for x in (a, b)]
        plate = mirror([(a, top[0]), (b, top[1]), (b, low[1]), (a, low[0])], side)
        slab("Ledge plate", "Slate", ledge, plate, 2, 0.55)
        bolt(ledge, *mirror([(-67, 477.2)], side)[0], 0.72)
        side_pod(side)
        canopy_quarter(side)


def area(name, color, pos, target, power, size, size_y=None):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = color
    data.shape = "RECTANGLE" if size_y else "DISK"
    data.size = size
    if size_y:
        data.size_y = size_y
    obj = place(name, data)
    obj.location = Vector(pos)
    obj.visible_camera = False
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return data


def studio(label="Kite 07", ambient=(0.05, 0.05, 0.066), level=0.5, exposure=-0.2, aspect="4:3"):
    span, width, height = ASPECTS[aspect]
    collection("08  |  Cabin illumination and camera")
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Night flight")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*ambient, 1)
    bg.inputs["Strength"].default_value = level
    data = bpy.data.cameras.new("Pilot eye")
    view = place(label + "  |  Forward", data)
    scene.camera = view
    data.type = "PERSP"
    data.lens = 36 * FOCAL / span
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36
    data.clip_start = 0.04
    data.clip_end = 20
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "8"
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = exposure
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 96
    scene.cycles.max_bounces = 5
    scene.cycles.use_denoising = True
    scene.cycles.seed = 27
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = width
    scene.render.resolution_y = height


def assemble(aspect="4:3"):
    wide = aspect == "16:9"
    palette()
    visor()
    console()
    wings(wide)
    studio(aspect=aspect)
    # Starlight through the canopy, with a faint violet return from the instruments.
    area("Canopy light", (1, 0.97, 0.95), (-0.2, 0.62, -0.16), (0, -0.28, -1.03), 23, 0.9, 0.3)
    area("Far rim", (0.86, 0.86, 1), (0.1, 0.24, -1.9), (0, -0.2, -1.0), 4.5, 0.7, 0.12)
    area("Warm return", (1, 0.72, 0.5), (0.62, 0.26, -0.5), (0.2, -0.3, -0.98), 1.6, 0.3)
    area("Instrument spill", (0.55, 0.28, 1), (0, -0.16, -0.70), (0, -0.28, -1.02), 0.10, 0.4, 0.1)
    area("Visor return", (0.7, 0.72, 1), (0, 0.02, -0.55), (0, 0.33, -0.97), 0.55, 0.5, 0.06)
    if wide:
        extend()


def options(arguments):
    """Split an optional --aspect from the positional render arguments."""
    arguments, aspect = list(arguments), "4:3"
    if "--aspect" in arguments:
        at = arguments.index("--aspect")
        if arguments[at + 1 : at + 2] not in (["4:3"], ["16:9"]):
            raise ValueError("Expected --aspect 4:3 or 16:9")
        aspect = arguments[at + 1]
        del arguments[at : at + 2]
    return arguments, aspect


def render(folder, width=1280, samples=12, device="CPU", source="", *, builder=assemble, aspect="4:3"):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use background factory-startup Blender")
    width, samples = int(width), int(samples)
    _, full, height = ASPECTS[aspect]
    if width not in (640, 1280, 1920, full) or not 1 <= samples <= 512:
        raise ValueError("Choose a standard preview size and 1 to 512 samples")
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    if source:
        bpy.ops.wm.open_mainfile(filepath=str(Path(source).resolve()), load_ui=False, use_scripts=False)
        saved = bpy.context.scene.render
        if saved.resolution_x * height != saved.resolution_y * full:
            raise ValueError("The saved scene was built for another aspect")
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        # Only builders with modeled side wings accept a wide view.
        builder(aspect) if aspect != "4:3" else builder()
    scene = bpy.context.scene
    scene.render.filepath = "//forward.png"
    bpy.context.preferences.filepaths.save_version = 0
    # Blender remembers a folder in its file browser. Blank it before saving.
    for space in (s for screen in bpy.data.screens for a in screen.areas for s in a.spaces):
        if space.type == "FILE_BROWSER" and space.params:
            space.params.directory = b"/" * 250
            space.params.directory = b"//"
    # The finishes are procedural. Pack anything an edited scene has added.
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "source.blend"), compress=True)
    scene.render.resolution_x = width
    scene.render.resolution_y = width * height // full
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    if device != "CPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = device
        prefs.get_devices()
        if not any(d.type == device for d in prefs.devices):
            raise RuntimeError("Missing selected render device")
        for card in prefs.devices:
            card.use = card.type == device
        scene.cycles.device = "GPU"
    scene.render.filepath = str(folder / "forward.png")
    # Keep the local path out of the PNG text.
    scene.render.use_stamp_filename = False
    print("Cabin parts", len(scene.objects))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    values, shape = options(sys.argv[sys.argv.index("--") + 1 :])
    render(*values, aspect=shape)

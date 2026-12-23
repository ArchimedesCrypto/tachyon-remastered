"""Author the original Kite 07 forward cabin. Run only in a clean background Blender."""

from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

FOCAL = 686.21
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


def finish(name, color, metal, rough, grain=0, emission=0):
    mat = bpy.data.materials.new(name)
    COLORS[name] = mat
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    connect = mat.node_tree.links.new
    shader = nodes.get("Principled BSDF")
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Base Color"].default_value = (*color, 1)
    if emission:
        shader.inputs["Emission"].default_value = (*color, 1)
        shader.inputs["Emission Strength"].default_value = emission
    if grain:
        coords = nodes.new("ShaderNodeTexCoord")
        texture = nodes.new("ShaderNodeTexNoise")
        texture.inputs["Scale"].default_value = grain
        texture.inputs["Detail"].default_value = 3.4
        texture.inputs["Roughness"].default_value = 0.68
        coords.location, texture.location = (-830, 260), (-605, 260)
        connect(coords.outputs["Object"], texture.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.location = (-315, 430)
        ramp.color_ramp.elements[0].color = tuple(c * 0.78 for c in color) + (1,)
        ramp.color_ramp.elements[1].color = tuple(c * 1.22 for c in color) + (1,)
        connect(texture.outputs["Fac"], ramp.inputs[0])
        connect(ramp.outputs[0], shader.inputs["Base Color"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.24 if metal < 0.6 else 0.115
        bump.inputs["Distance"].default_value = 0.00025
        bump.location = (-300, 20)
        connect(texture.outputs["Fac"], bump.inputs["Height"])
        connect(bump.outputs["Normal"], shader.inputs["Normal"])


def palette():
    finish("Pressure shell", (0.50, 0.52, 0.48), 0.32, 0.30, 372)
    finish("Edge", (0.23, 0.27, 0.315), 0.88, 0.26, 560)
    finish("Blue steel", (0.046, 0.076, 0.107), 0.67, 0.28, 480)
    finish("Ink", (0.017, 0.026, 0.04), 0.49, 0.40, 620)
    finish("Seal", (0.006, 0.009, 0.014), 0.02, 0.58, 830)
    finish("Well", (0.002, 0.004, 0.006), 0.15, 0.68)
    finish("Copper", (0.43, 0.13, 0.033), 0.86, 0.25, 440)
    finish("Gold", (0.71, 0.36, 0.073), 0.76, 0.24, 490)
    finish("Rescue", (0.72, 0.105, 0.018), 0.28, 0.32, 340)
    finish("Pearl", (0.80, 0.86, 0.83), 0.10, 0.29, 0, 0.5)
    finish("Cold", (0.043, 0.66, 0.84), 0.17, 0.21, 0, 3.2)
    finish("Warm", (1, 0.35, 0.025), 0.05, 0.23, 0, 3.6)
    finish("Cerulean", (0.024, 0.17, 0.24), 0.38, 0.4, 0, 0.67)
    finish("Lens", (0.008, 0.048, 0.072), 0.32, 0.13)


def point(x, y, d):
    # Camera at the pilot's eye looking down -Z. Coordinates become actual metres.
    return ((x - 320) * d / FOCAL, (240 - y) * d / FOCAL, -d)


def mesh(name, material, points, faces, width=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.materials.append(COLORS[material])
    if data.validate(verbose=True):
        raise ValueError("Invalid cockpit component " + name)
    data.update()
    obj = place(name, data)
    if width:
        bevel = obj.modifiers.new("Rolled edges", "BEVEL")
        bevel.width = width
        bevel.segments = 3
        bevel.limit_method = "ANGLE"
        bevel.angle_limit = 0.45
        bevel.harden_normals = True
        data.use_auto_smooth = True
        obj.modifiers.new("Surface normals", "WEIGHTED_NORMAL").keep_sharp = True
    return obj


def block(name, material, profile, d, thickness=3, fillet=0.6):
    """Extrude a closed front profile, leaving the side faces in perspective."""
    rim = [point(x, y, d) for x, y in profile]
    n = len(rim)
    area = sum(rim[i][0] * rim[(i + 1) % n][1] - rim[i][1] * rim[(i + 1) % n][0] for i in range(n))
    if area < 0:
        rim.reverse()
    depth = thickness * d / FOCAL
    points = rim + [(x, y, z - depth) for x, y, z in rim]
    faces = [list(range(n)), list(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, i + n, j + n, j])
    return mesh(name, material, points, faces, fillet * d / FOCAL)


def cut(x, y, w, h, c):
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


def plate(name, material, x, y, w, h, d, c=0.65, f=0.25, t=2):
    return block(name, material, cut(x, y, w, h, min(c, w * 0.38, h * 0.38)), d, t, f)


def disk(name, material, x, y, r, d, n=24, t=1, bevel=0.13):
    return block(
        name,
        material,
        [(x + r * cos(2 * pi * i / n), y + r * sin(2 * pi * i / n)) for i in range(n)],
        d,
        t,
        bevel,
    )


def tube(name, material, guide, radius, d):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius * d / FOCAL
    data.bevel_resolution = 4
    data.fill_mode = "FULL"
    data.use_fill_caps = True
    section = data.splines.new("POLY")
    section.points.add(len(guide) - 1)
    for obj, (x, y) in zip(section.points, guide):
        obj.co = (*point(x, y, d), 1)
    data.materials.append(COLORS[material])
    return place(name, data)


def fastener(x, y, d, r=1.25):
    disk("Retaining ring", "Seal", x, y, 1.15 * r, d, 20, 0.68)
    disk("Anodized bolt", "Edge", x, y, 0.81 * r, d - 0.001, 16, 0.55)
    disk("Allen socket", "Well", x, y, 0.39 * r, d - 0.00135, 6, 0.2, 0.035)


def text(body, x, y, d, size, mat="Pearl"):
    data = bpy.data.curves.new("Stencil " + body, "FONT")
    data.body, data.size = body, size * d / FOCAL
    data.space_character = 1.15
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.extrude = 0.000025
    data.materials.append(COLORS[mat])
    obj = place("Stencil " + body, data)
    obj.location = point(x, y, d)


def mirror(guide, s):
    return [(x if s == -1 else 640 - x, y) for x, y in guide]


def overhead():
    collection("01  |  Canopy latch")
    block(
        "Roof spar",
        "Seal",
        [(102, -21), (538, -21), (457, 14), (388, 23), (359, 34), (281, 34), (252, 23), (183, 14)],
        1.03,
        32,
        2,
    )
    block(
        "Recessed liner",
        "Blue steel",
        [(106, -19), (534, -19), (465, 11), (389, 20), (355, 30), (285, 30), (251, 20), (175, 11)],
        1.023,
        9,
        1.8,
    )
    for s in (-1, 1):

        def flip(x):
            return x if s == -1 else 640 - x

        block(
            "Ivory sun visor",
            "Pressure shell",
            mirror([(134, -18), (284, -18), (274, 12), (250, 17), (178, 8)], s),
            0.997,
            17,
            1.75,
        )
        block("Hood inset", "Ink", mirror([(168, -4), (260, -4), (253, 11), (195, 5)], s), 0.991, 6, 1.1)
        tube("Visor reveal", "Edge", mirror([(145, -6), (181, 8), (247, 16), (276, 11)], s), 0.66, 0.987)
        tube(
            "Heater conductor",
            "Copper",
            mirror([(144, -6), (179, 10.8), (246, 20), (281, 27)], s),
            0.65,
            0.982,
        )
        for i in range(9):
            x = 195 + 5.7 * i
            y = 0.6 + (x - 195) * 0.113
            block(
                "Visor louver",
                "Blue steel",
                mirror([(x, -5), (x + 3.3, -5), (x + 1.2, y + 2.2), (x - 2, y + 1.9)], s),
                0.986,
                3.8,
                0.37,
            )
        for x, y in [(186, 2.3), (261, 7.4), (283, 18)]:
            fastener(flip(x), y, 0.978, 1.56)
        block(
            "Latch linkage",
            "Edge",
            mirror([(267, -10), (311, -10), (297, 26), (282, 26), (271, 16)], s),
            0.974,
            18,
            1.5,
        )
        block(
            "Floating tongue",
            "Ink",
            mirror([(271, -7), (291, -7), (285, 19), (277, 16)], s),
            0.968,
            7,
            0.8,
        )
        block(
            "Pull tab", "Rescue", mirror([(275, -3), (282, -3), (280, 11), (276, 10)], s), 0.962, 5, 0.5
        )
        for j in range(3):
            tube("Latch knurl", "Ink", mirror([(276, 1 + 2.8 * j), (280, 1.6 + 2.8 * j)], s), 0.31, 0.96)
        tube("Edge guide", "Cold", mirror([(189, 11.5), (218, 15.2)], s), 0.33, 0.978)
    block(
        "Central bracket",
        "Blue steel",
        [(286, -8), (354, -8), (350, 14), (338, 29), (302, 29), (290, 14)],
        0.958,
        12,
        1.5,
    )
    plate("Overhead hatch", "Seal", 294, -8, 52, 25, 0.951, 3, 1, 9)
    plate("Flight number", "Ink", 296, -8, 48, 23, 0.947, 2, 0.7, 5)
    text("K I T E   0 7", 320, 6, 0.946, 5)
    plate("Latch indicator well", "Well", 307, 19, 26, 6, 0.953, 1.3, 0.65, 6)
    for i in range(5):
        plate("Latch lamp", "Cold" if i != 2 else "Warm", 309 + i * 4.6, 21, 3.4, 1.6, 0.952, 0.27, 0.07)
    for x in (296.5, 343.5):
        fastener(x, 18, 0.941, 1.43)
    for j in range(13):
        u = 296 + 3.8 * j
        block(
            "Under-lip grille",
            "Ink",
            [(u, 31.1), (u + 2.1, 31.1), (u + 1.8, 33.3), (u - 0.3, 33.3)],
            1.023,
            2,
            0.2,
        )
    for x in (289, 351):
        fastener(x, 30.3, 0.971, 1.22)


def console():
    collection("02  |  Structural console")
    block(
        "Undertray",
        "Seal",
        [
            (-44, 399),
            (126, 350),
            (200, 350),
            (231, 329),
            (409, 329),
            (440, 350),
            (514, 350),
            (684, 399),
            (684, 510),
            (-44, 510),
        ],
        1.17,
        34,
        3,
    )
    block(
        "Radar bridge",
        "Blue steel",
        [(151, 375), (234, 330), (406, 330), (489, 375), (449, 501), (191, 501)],
        1.134,
        46,
        3,
    )
    block(
        "Defrost seal",
        "Seal",
        [(180, 359), (232, 326), (408, 326), (460, 359), (436, 380), (204, 380)],
        1.112,
        25,
        2,
    )
    block(
        "Sight fairing",
        "Pressure shell",
        [(184, 360), (236, 328), (404, 328), (456, 360), (402, 412), (238, 412)],
        1.099,
        23,
        2.7,
    )
    block(
        "Central avionics",
        "Ink",
        [
            (199, 357),
            (238, 333),
            (402, 333),
            (441, 357),
            (431, 398),
            (408, 437),
            (385, 483),
            (255, 483),
            (232, 437),
            (209, 398),
        ],
        1.082,
        28,
        3,
    )
    tube("Glare shield", "Ink", [(181, 359), (233, 327), (407, 327), (459, 359)], 1.75, 1.067)
    tube("Upper fillet", "Edge", [(195, 352), (235, 328), (405, 328), (445, 352)], 0.51, 1.059)
    for x in (244, 390):
        plate("Tracking strip", "Seal", x, 329.3, 6.5, 4.3, 1.052, 1, 0.43, 4)
        plate("Strip lamp", "Cold", x + 0.75, 330.3, 5, 1.7, 1.05, 0.4, 0.16)
    plate("Emitter housing", "Ink", 258, 326.8, 124, 12, 1.054, 3.2, 1.1, 9)
    plate("Emitter lip", "Edge", 271, 327.3, 98, 8, 1.05, 2, 0.71, 7)
    plate("Emitter slot", "Well", 273, 328.7, 94, 5, 1.047, 1.6, 0.47, 6)
    for i in range(16):
        plate("Projector element", "Lens", 276 + i * 5.6, 329.4, 4.2, 2.8, 1.045, 0.32, 0.2, 3)
        plate("Projector slit", "Cerulean", 276.45 + i * 5.6, 330.1, 3.2, 0.64, 1.044, 0.17, 0.08)
    for x in (264, 376):
        fastener(x, 331.8, 1.04, 1.45)

    collection("03  |  Twin equipment bays")
    for side in (-1, 1):

        def panel(name, material, points, d, thickness=6, fillet=1):
            return block(name, material, mirror(points, side), d, thickness, fillet)

        def hose(name, material, points, r, d):
            return tube(name, material, mirror(points, side), r, d)

        def x(u):
            return u if side == -1 else 640 - u

        panel(
            "Console shoulder",
            "Seal",
            [
                (-34, 376),
                (18, 333),
                (93, 333),
                (144, 344),
                (196, 346),
                (215, 365),
                (215, 485),
                (-34, 485),
            ],
            1.102,
            27,
            2.5,
        )
        panel(
            "Padded leather ridge",
            "Ink",
            [
                (-28, 378),
                (23, 336),
                (91, 336),
                (147, 346),
                (191, 348),
                (200, 366),
                (195, 389),
                (-28, 445),
            ],
            1.091,
            10,
            2,
        )
        panel(
            "Brushed crown",
            "Blue steel",
            [(0, 369), (30, 340), (84, 340), (132, 349), (178, 350), (193, 368), (175, 387), (12, 396)],
            1.077,
            13,
            1.5,
        )
        panel(
            "Upper bridge rail",
            "Pressure shell",
            [(57, 338), (91, 338), (144, 348), (184, 349), (188, 355), (130, 355), (96, 348), (59, 347)],
            1.064,
            9,
            0.92,
        )
        hose("Ridge seam", "Edge", [(8, 344), (22, 333), (92, 333), (143, 343), (186, 345)], 0.78, 1.066)
        hose("Expansion seal", "Seal", [(23, 337), (87, 337), (140, 346), (177, 347)], 1.19, 1.053)
        hose(
            "Copper lumen",
            "Copper",
            [(6, 355), (24, 340.5), (84, 340.5), (138, 350), (182, 352)],
            1.03,
            1.045,
        )
        for j in range(3):
            a = 26 + 10 * j
            panel(
                "Cooling slot",
                "Seal",
                [(a, 339), (a + 7, 339), (a + 3, 345), (a - 4, 345)],
                1.035,
                4,
                0.52,
            )
            hose("Cooling vane", "Edge", [(a - 1.8, 343.7), (a + 2, 343.7)], 0.41, 1.03)
        panel(
            "Side screen board",
            "Blue steel",
            [(-8, 366), (16, 346), (91, 346), (110, 358), (222, 358), (239, 419), (224, 487), (-8, 487)],
            1.025,
            25,
            2,
        )
        panel(
            "Main recess",
            "Seal",
            [(-8, 377), (15, 349), (90, 349), (103, 360), (220, 360), (222, 446), (210, 471), (-8, 471)],
            1.014,
            12,
            2.1,
        )
        panel(
            "Riser",
            "Ink",
            [(181, 352), (208, 344), (231, 336), (237, 349), (220, 384), (174, 370)],
            1.006,
            14,
            1,
        )
        panel(
            "Yoke cap",
            "Blue steel",
            [(178, 352), (216, 340), (226, 341), (218, 357), (183, 357)],
            0.998,
            7,
            1.1,
        )
        panel(
            "Coolant well",
            "Seal",
            [(180, 353), (216, 342), (220, 342), (213, 354), (183, 355)],
            0.993,
            6,
            0.47,
        )
        for i in range(6):
            u = 189 + i * 4.15
            h = (u - 187) * 0.27
            panel(
                "Air return fin",
                "Edge",
                [(u, 353 - h), (u + 1.6, 352.6 - h), (u - 0.7, 355), (u - 2.4, 355)],
                0.987,
                6,
                0.22,
            )
        hose("Stepped edge", "Copper", [(168, 358), (181, 358), (215, 357), (227, 342)], 0.73, 0.985)
        panel(
            "Radar wing",
            "Ink",
            [
                (217, 364),
                (233, 340),
                (247, 334),
                (253, 351),
                (246, 367),
                (277, 450),
                (238, 480),
                (216, 468),
            ],
            0.978,
            22,
            2,
        )
        panel(
            "Radial support",
            "Blue steel",
            [(222, 370), (237, 344), (247, 341), (247, 371), (261, 395), (252, 454), (230, 449)],
            0.968,
            15,
            1.7,
        )
        hose(
            "Radius gasket",
            "Seal",
            [(231, 364), (231, 381), (235, 401), (247, 425), (255, 459)],
            4.7,
            0.96,
        )
        hose(
            "Protective lip",
            "Edge",
            [(225, 362), (225, 387), (229, 408), (243, 436), (250, 467)],
            1.2,
            0.949,
        )
        hose("Panel lighting", "Cerulean", [(224, 387), (227.5, 407), (241.4, 436)], 0.53, 0.947)
        for i in range(4):
            y = 433 + i * 6.1
            panel(
                "Lower chevron",
                "Seal",
                [
                    (222 + i * 1.1, y),
                    (235 + i * 1.6, y + 1),
                    (237 + i * 1.6, y + 4),
                    (223 + i * 1.1, y + 3),
                ],
                0.943,
                6,
                0.41,
            )
            hose(
                "Chevron vane",
                "Blue steel",
                [(224 + i * 1.1, y + 0.74), (234 + i * 1.6, y + 1.52)],
                0.54,
                0.939,
            )
        for u, v in [(86, 345), (114, 349), (162, 353), (180, 354), (231, 351), (240, 417), (227, 459)]:
            fastener(x(u), v, 0.931, 1.38)
    collection("04  |  Scope cradle")
    for rx, ry, r, m, d in [
        (71.5, 50, 4.4, "Seal", 0.97),
        (70.8, 49, 2.1, "Edge", 0.96),
        (68, 47.3, 2.25, "Ink", 0.953),
        (65, 44, 1.12, "Copper", 0.941),
    ]:
        tube(
            "Scope hoop",
            m,
            [(321 + rx * cos(i * pi / 80), 422 + ry * sin(i * pi / 80)) for i in range(161)],
            r,
            d,
        )
    disk("Scope bowl", "Ink", 321, 424, 45, 0.945, 72, 9, 1)
    for side in (-1, 1):
        for radius, material, depth in [
            (10, "Seal", 0.928),
            (8.8, "Edge", 0.916),
            (7.6, "Ink", 0.911),
            (6.5, "Blue steel", 0.909),
        ]:
            disk("Captive encoder", material, 321 + side * 73, 385.4, radius, depth, 24, 3, 0.57)
        for j in range(18):
            a = 2 * pi * j / 18
            tube(
                "Encoder detent",
                "Edge",
                [(321 + side * 73 + cos(a) * r, 385.4 + sin(a) * r) for r in (6.65, 7.42)],
                0.21,
                0.902,
            )
        mark = 321 + side * 73
        tube("Witness line", "Pearl", [(mark, 384), (mark - 1.8 * side, 380.2)], 0.52, 0.901)
    for u, v in [(277, 385), (365, 385), (267, 455), (375, 455)]:
        fastener(u, v, 0.904, 1.32)
    collection("05  |  Sill and service access")
    block(
        "Deck sill",
        "Blue steel",
        [(-24, 462), (209, 462), (265, 471), (375, 471), (431, 462), (664, 462), (664, 510), (-24, 510)],
        0.911,
        26,
        2.1,
    )
    for side in (-1, 1):
        block(
            "Lower cushion",
            "Seal",
            mirror([(-22, 461), (210, 461), (222, 473), (222, 501), (-22, 501)], side),
            0.898,
            12,
            2,
        )
        block(
            "Shoulder inlay",
            "Pressure shell",
            mirror(
                [
                    (-21, 467),
                    (22, 467),
                    (42, 477),
                    (126, 477),
                    (139, 467),
                    (188, 467),
                    (208, 486),
                    (-21, 493),
                ],
                side,
            ),
            0.89,
            12,
            1.2,
        )
        tube(
            "Service split",
            "Edge",
            mirror([(-8, 470), (19, 470), (40, 480), (130, 480), (141, 470), (187, 470)], side),
            0.68,
            0.882,
        )
        for j in range(6):
            x = 42 + 13.7 * j
            block(
                "Switch boot", "Blue steel", mirror(cut(x, 466.5, 11.8, 10, 1.1), side), 0.883, 7, 0.85
            )
            block("Switch", "Ink", mirror(cut(x + 0.9, 467.5, 10, 7, 1.3), side), 0.877, 5, 0.75)
            block(
                "Switch backlight",
                "Cerulean" if j != 4 else "Warm",
                mirror(cut(x + 2.5, 469, 5.8, 0.94, 0.28), side),
                0.875,
                1.5,
                0.16,
            )
        for j in range(4):
            x = 151 + j * 7.5
            block(
                "Knockout",
                "Ink",
                mirror([(x, 471), (x + 4, 471), (x + 9, 480), (x + 5, 480)], side),
                0.868,
                4,
                0.55,
            )
        for u, v in [(12, 474), (193, 476), (227, 472), (254, 476)]:
            fastener(u if side == -1 else 640 - u, v, 0.861, 1.8)
    plate("Release bar", "Seal", 262, 465, 116, 25, 0.893, 7, 1.75, 12)
    plate("Release shroud", "Edge", 268, 468, 104, 22, 0.887, 4, 1.1, 7)
    plate("Release bezel", "Ink", 270, 470, 100, 19, 0.882, 4, 1.35, 7)
    plate("Emergency release", "Rescue", 285, 473, 70, 17, 0.878, 3, 0.7, 4)
    text("P U L L    T O    R E L E A S E", 320, 476, 0.8765, 2.88)


def area(name, color, pos, point, power, size, size_y=None):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.color = color
    data.shape = "RECTANGLE" if size_y else "DISK"
    data.size = size
    if size_y:
        data.size_y = size_y
    obj = place(name, data)
    obj.location = Vector(pos)
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def studio(label="Kite 07"):
    collection("06  |  Cabin illumination and camera")
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Night flight")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.088, 0.165, 0.236, 1)
    bg.inputs["Strength"].default_value = 0.45
    data = bpy.data.cameras.new("Pilot eye")
    view = place(label + "  |  Forward", data)
    scene.camera = view
    data.type = "PERSP"
    data.lens = 36 * FOCAL / 640
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36
    data.clip_start = 0.04
    data.clip_end = 20
    area("Left window", (1, 0.85, 0.68), (-0.72, 0.47, -0.71), (0, -0.04, -1.09), 8.6, 0.54, 0.11)
    area("Right window", (0.43, 0.77, 1), (0.71, 0.36, -0.64), (0, 0, -1), 7.8, 0.32, 0.44)
    area(
        "Instrument spill", (0.18, 0.69, 1), (-0.04, -0.173, -0.77), (0, -0.3, -1.07), 0.46, 0.55, 0.056
    )
    area("Visor spill", (0.38, 0.72, 1), (0, 0.13, -0.74), (0, 0.32, -1), 0.57, 0.44, 0.04)
    area("Shoulder rim", (1, 0.37, 0.11), (-0.25, 0.14, -1.3), (0, -0.09, -0.97), 4.4, 0.26)
    area("Upper softbox", (0.84, 0.92, 1), (0.078, 0.7, -0.87), (0, -0.08, -1), 3.9, 0.55, 0.33)
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "8"
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = -0.58
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.max_bounces = 5
    scene.cycles.use_denoising = True
    scene.cycles.seed = 27
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 2880
    scene.render.resolution_y = 2160


def render(folder, width=1280, samples=12, device="CPU", source="", *, builder=None):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use background factory-startup Blender")
    width, samples = int(width), int(samples)
    if width not in (640, 1280, 1920, 2880) or not 1 <= samples <= 512:
        raise ValueError("Choose a standard preview size and 1 to 512 samples")
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    if source:
        bpy.ops.wm.open_mainfile(filepath=str(Path(source).resolve()), load_ui=False, use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        palette()
        if builder:
            builder()
        else:
            overhead()
            console()
            studio()
    scene = bpy.context.scene
    scene.render.filepath = "//forward.png"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "source.blend"), compress=True)
    scene.render.resolution_x = width
    scene.render.resolution_y = width * 3 // 4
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
    print("Cabin parts", len(scene.objects))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render(*sys.argv[sys.argv.index("--") + 1 :])

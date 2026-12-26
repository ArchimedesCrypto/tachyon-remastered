"""Render E13/E14 plates with Blender 3.3.1.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/frontend_plates.py -- all
"""

import argparse
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.studio import briefing, celestial, stage, stills  # noqa: E402


def title_splash(scene):
    celestial.space(scene, 145, (0.23, 0.054, 0.014), (0.98, 0.36, 0.062))
    stills.transit(scene, (10, -18, 4), 18, (0.67, 0.51), 0.41)
    briefing.ship(scene, "kite", (-12, 18, 7), -12, (0.36, 0.48), 0.51, -9, burn=5)
    briefing.ship(scene, "sable", (17, 12, 6), 9, (0.77, 0.35), 0.29, 4, burn=4)
    briefing.light(scene, (1, 0.73, 0.46), (0.49, 0.4, 1))


def credits_bg(scene):
    celestial.space(scene, 418, (0.036, 0.021, 0.085), (0.25, 0.22, 0.45))
    briefing.ship(scene, "galspan_station", (19, -25, 7), -14, (0.776, 0.415), 0.314, 46)
    stage.light(scene, "Occulted sun", (44, 72, 18), (18, 46, 0), 64000, (0.54, 0.43, 1), 8)


def casino_slots(scene):
    # Orthographic drafting units are one centimetre per logical pixel.
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 6.4
    stage.ambient(scene, (0.35, 0.27, 0.54), 0.42)

    def finish(name, tint, metal=0.75, rough=0.3, glow=0):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        if glow:
            shader = mat.node_tree.nodes["Principled BSDF"]
            shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
            shader.inputs["Specular"].default_value = 0.04
            shader.inputs["Emission"].default_value = (*tint, 1)
            shader.inputs["Emission Strength"].default_value = glow
        else:
            stage.weathered(mat, tint, metal, rough, 0.48, 0.65)
        return mat

    enamel = finish("Aubergine", (0.136, 0.072, 0.21))
    nickel = finish("Nickel", (0.48, 0.47, 0.58), 0.92, 0.22)
    brass = finish("Burnished brass", (0.67, 0.28, 0.052), 0.84)
    iron = finish("Blued iron", (0.042, 0.031, 0.076))
    felt = finish("Black glass", (0.008, 0.003, 0.016), glow=1)
    lamp = finish("Filament", (1, 0.32, 0.042), glow=6)
    tube = finish("Argon", (0.38, 0.065, 1), glow=3)

    def part(points, front, mat, bevel):
        mesh = bpy.data.meshes.new(mat.name)
        vertices = [
            ((x - 320) / 100, y / 100, (240 - z) / 100) for y in (front + 5, front) for x, z in points
        ]
        n = len(points)
        faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
        faces.extend((i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n))
        mesh.from_pydata(vertices, [], faces)
        obj = stage.item(mat.name, mesh, scene.collection)
        mesh.materials.append(mat)
        edge = obj.modifiers.new("Rolled lip", "BEVEL")
        edge.width, edge.segments = bevel / 100, 4
        obj.modifiers.new("Machined faces", "WEIGHTED_NORMAL")

    def panel(x, z, w, h, depth, mat, cut=2, bevel=0.7):
        r, b, c = x + w, z + h, min(cut, w * 0.4, h * 0.4)
        part(
            [(x + c, z), (r - c, z), (r, z + c), (r, b - c), (r - c, b), (x + c, b), (x, b - c), (x, z + c)],
            depth,
            mat,
            bevel,
        )

    def stud(x, z, radius, depth, mat):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=48,
            radius=radius / 100,
            depth=0.036,
            rotation=(1.570796327, 0, 0),
            location=((x - 320) / 100, depth / 100, (240 - z) / 100),
        )
        obj = bpy.context.object
        obj.data.materials.append(mat)
        edge = obj.modifiers.new("Chamfer", "BEVEL")
        edge.width, edge.segments = 0.008, 3

    panel(-24, -20, 688, 520, 8, iron)
    for side in (0, 1):
        x = 565 if side else 12
        for i in range(7):
            panel(x + i * 8, 25, 6, 420, 6, nickel if i % 3 else brass)
        for z in range(32, 448, 12):
            panel(x - 3, z, 63, 8, 3, iron)
        for z in (118, 392):
            panel(x - 6, z, 74, 18, 1, nickel)
            panel(x, z + 6, 62, 5, 0, tube)
    part(
        [
            (49, 120),
            (134, 120),
            (154, 99),
            (502, 99),
            (530, 127),
            (530, 153),
            (554, 153),
            (554, 381),
            (529, 405),
            (301, 405),
            (278, 430),
            (133, 430),
            (133, 402),
            (49, 402),
            (49, 237),
            (111, 237),
            (111, 157),
            (49, 157),
        ],
        0,
        enamel,
        2,
    )
    panel(122, 119, 400, 278, -2, nickel, 13, 2)
    panel(126, 123, 392, 270, -3, iron, 10)
    for x in (141, 269, 397):
        panel(x - 9, 130, 121, 257, -5, enamel, 7, 2)
        panel(x - 4, 134, 111, 249, -7, brass, 4)
        panel(x - 2, 136, 107, 245, -8, nickel)
        panel(x, 138, 103, 241, -9, felt, 1, 0.2)
    for x in (246, 374):
        for z in (172, 251, 332):
            panel(x, z, 21, 13, -10, nickel)
            panel(x + 2, z + 3, 17, 7, -11, brass)
    for x, z in ((66, 255), (66, 332), (99, 125), (149, 415), (535, 286), (513, 132), (130, 132)):
        stud(x, z, 8, -4, iron)
        stud(x, z, 5, -7, nickel)
        panel(x - 3, z - 0.8, 6, 1.6, -9, felt)
    for z in (178, 258, 338):
        panel(110, z - 7, 17, 14, -4, brass)
        panel(113, z - 3, 10, 6, -6, lamp)
    part([(-12, 2), (522, 2), (549, 29), (594, 29), (613, 51), (613, 107), (-12, 107)], -4, enamel, 2)
    for x, z, w in (
        (194, 32, 139),
        (343, 32, 96),
        (194, 65, 139),
        (349, 65, 26),
        (388, 65, 26),
        (426, 65, 26),
    ):
        panel(x - 3, z - 3, w + 6, 31, -6, nickel, 10)
        panel(x, z, w, 25, -8, felt, 9)
    for radius, mat, depth in ((42, nickel, -7), (37, brass, -10), (33, iron, -13), (29, felt, -16)):
        stud(561, 69, radius, depth, mat)
    for z in range(22, 93, 10):
        panel(8, z, 151, 7, -6, iron)
        panel(9, z, 149, 2, -7, nickel)
    part([(-10, 440), (285, 440), (313, 412), (652, 412), (652, 490), (-10, 490)], -4, enamel, 2)
    for x in range(319, 630, 13):
        panel(x, 434, 9, 35, -6, iron)
    for z in (8, 470):
        panel(0, z, 508 if z == 8 else 640, 6, -7, brass)
        panel(0, z + 2, 508 if z == 8 else 640, 2, -9, tube)
    for x in range(18, 286, 22):
        stud(x, 455, 6, -7, brass)
        stud(x, 455, 3, -10, lamp)
    for x, z, power, tint in (
        (-3, 2, 230, (0.65, 0.48, 1)),
        (3, -1, 155, (1, 0.62, 0.36)),
        (0, 3, 210, (0.71, 0.8, 1)),
        (0, -3, 95, (0.49, 0.21, 1)),
    ):
        stage.light(scene, "Strip", (x, -3, z), (0, 0, 0), power, tint, 3.2, 0.38)


def render(name, draft):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use a fresh background Blender process")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage.settings(scene, 800 if draft else 2880, 4 if draft else 64, "OPTIX")
    scene.cycles.use_adaptive_sampling = False
    scene.view_settings.exposure = -1.16
    scene.camera.location = (0, -74, 0)
    scene.camera.data.lens = 67
    scene.camera.data.shift_y = 0
    scene.camera.data.clip_end = 1024
    SCENES[name](scene)
    directory = ROOT / (".local/frontend-previews" if draft else "assets/studies/frontend/r01")
    directory.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(directory / (name + ".png"))
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError("Failed to render " + name)


SCENES = {"casino_slots": casino_slots, "title_splash": title_splash, "credits_bg": credits_bg}
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=["all", *SCENES])
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for key in SCENES if args.name == "all" else [args.name]:
        render(key, args.draft)

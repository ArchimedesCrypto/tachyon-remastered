"""Original Sol station kits. Run python -m tools.studio.ocf_sol_extra_stations build|compare.

The builder only consumes names, placement transforms and module envelopes.
The shared comparison worker renders transient references in an unsaved scene.
"""

from math import cos, sin, tau
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from tools.studio import (  # noqa: E402
    library,
    ocf_probe as probe,
    ocf_specialty_stations as specialty,
)
from tools.studio import ocf_starbases_b as base  # noqa: E402
from tools.studio.ocf_industrial_stations import Industrial, measure  # noqa: E402
from tools.studio.ocf_starbases_b import DARK, FACIA, PAINT, PRIVATE, SCALE, STEEL, TRIM  # noqa: E402

STATIONS = {"ganymede_station": "GANYMEDE", "mira_vista_shipyard": "MIRVISTA"}
PALETTES = {
    "atlantic_casino": ("525861", "797871", "886b42", "b59560"),
    "ganymede_station": ("595957", "837c6c", "846044", "b5ac96"),
    "mira_vista_shipyard": ("475361", "77828a", "896d4d", "b6c7cc"),
}

# Study 54-B. Each row gives the outside and inside ends of the X and Z
# strokes, then their widths. B opens away from the shared transverse seam.
# The slight asymmetry of the two halves is intentional.
BAY = (
    (
        (-90.3675, -30.071),
        (90.3453, 30.049),
        (-178.8469, -136.7497),
        (94.6203, 52.5231),
        (16.4446, 16.4446),
        (13.1554, 13.1554),
    ),
    (
        (-142.4415, -98.5896),
        (142.4192, 98.5673),
        (-42.11334, -73.6024),
        (-42.11334, -10.6243),
        (13.7037, 13.7037),
        (5.2623, 5.2623),
    ),
)
PLATFORM = (
    (
        (-26.6379, 0),
        (26.5367, 0),
        (-51.2853, -30.7547),
        (50.9174, 30.534),
        (6.6729, 6.6476),
        (6.4158, 6.3698),
    ),
    (
        (-51.6613, -31.6426),
        (51.465, 31.5223),
        (0, -15.3567),
        (0, 15.2465),
        (6.6729, 6.6476),
        (2.5663, 2.5479),
    ),
)


def chart(xz, bay):
    """Texel-edge coordinates, with a dark gutter around each deck."""
    if bay:
        return (xz + [0, 40]) * [1.5, 0.72] + [256, 256]
    return xz * 1.35 + [768, 256]


def landing_finish(ink):
    from tools.studio.finishes import texture

    # Integrate the two non-overlapping rectangles of each L over each
    # pixel in linear light. This is an exact box filter, including at joins.
    coverage = np.zeros((512, 1024))

    def fill(x0, z0, x1, z1):
        a, b = chart(np.array([[x0, z0], [x1, z1]]), bay)
        low, high = np.minimum(a, b), np.maximum(a, b)
        x, y = np.floor(low).astype(int)
        u, v = np.ceil(high).astype(int)
        i, j = np.meshgrid(np.arange(x, u), np.arange(y, v))
        dx = np.minimum(i + 1, high[0]) - np.maximum(i, low[0])
        dy = np.minimum(j + 1, high[1]) - np.maximum(j, low[1])
        coverage[y:v, x:u] += dx * dy

    for bay, strokes in ((True, BAY), (False, PLATFORM)):
        for left, right, back, front, widths, depths in strokes:
            for (x, end_x), width in zip((left, right), widths):
                for (z, end_z), depth in zip((back, front), depths):
                    bend_x = x + np.sign(end_x - x) * width
                    bend_z = z + np.sign(end_z - z) * depth
                    fill(x, z, end_x, bend_z)
                    fill(x, bend_z, bend_x, end_z)

    tree = ink.node_tree
    shader = tree.nodes["Principled BSDF"]
    light = tree.nodes.new("ShaderNodeTexImage")
    linear = coverage[:, :, None] * [0.018, 0.95, 0.012]
    srgb = np.where(
        linear <= 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055
    )
    light.image = texture("Landing corners", srgb)
    tree.links.new(light.outputs[0], shader.inputs["Emission"])

    # Ink also covers unmarked hull parts. Reserve the central gutter
    # for their original metal and roughness, away from both runway charts.
    surface = np.full((32, 64, 3), [1, 0.7, 0.0])
    surface[:4, 31:33] = [1, 0.35, 0.76]
    mr = tree.nodes.new("ShaderNodeTexImage")
    mr.image = texture("Pavement finish", surface, color=False)
    split = tree.nodes.new("ShaderNodeSeparateColor")
    tree.links.new(mr.outputs[0], split.inputs[0])
    tree.links.new(split.outputs[1], shader.inputs["Roughness"])
    tree.links.new(split.outputs[2], shader.inputs["Metallic"])


def paint_decks(parts):
    """Use the registered slab itself, with one near-derived fit for both LODs."""
    import bpy
    from tools.studio.starbase_docks import AXES, calibration, vertices

    scale, offset = calibration(probe.triangles(parts).reshape(-1, 3))
    landing_finish(bpy.data.materials[DARK])
    for level in ("near", "far"):
        for obj in bpy.data.collections[level].objects:
            if obj.active_material.name != DARK:
                continue
            mesh = obj.data
            uv = mesh.uv_layers.active.data
            for loop in uv:
                loop.uv = (0.5, 0.0625)
            group = obj.name.split(" | ")[0]
            if group not in ("ILANDBAY", "YILPLTFR2", "ILPLATFM"):
                continue
            bay = group == "ILANDBAY"
            points = vertices(obj) * scale + offset
            for part in parts.values():
                if part["key"].split(".")[0].removeprefix("GAN") != group:
                    continue
                origin, basis = part["origin"], part["matrix"]
                local = (points - origin) @ basis
                # Opposed bays share an object. Retain the socket-registered
                # surface and both Z limits. Extend the underside into the hull.
                here = abs(local[:, 2]) < 400
                if bay:
                    local[here, 0] = np.sign(local[here, 0]) * 154
                    local[here & (local[:, 1] < 33), 1] = 22
                else:
                    local[here & (local[:, 1] > 15), 1] = 31.867462
                points[here] = local[here] @ basis.T + origin
                for face in mesh.polygons:
                    if face.normal.z < 0.99 or not here[face.vertices[0]]:
                        continue
                    for i in face.loop_indices:
                        xz = local[mesh.loops[i].vertex_index, [0, 2]]
                        uv[i].uv = chart(xz, bay) / [1024, 512]
            xyz = ((points - offset) / scale) @ AXES.T
            mesh.vertices.foreach_set("co", xyz.astype("f").ravel())
            mesh.update()
    return scale, offset


class Sol(specialty.Specialty):
    enamel = PAINT
    casino = False

    def pad(self):
        """Keep the corner castings and perimeter lamps clear of the flush deck."""
        self.square(DARK, [(0, 175), (32, 166)])
        for x in (-1, 1):
            for z in (-1, 1):
                self.loft(
                    TRIM,
                    [
                        [(x * a, h, z * b) for a, b in ring]
                        for h, ring in [
                            (
                                0,
                                [
                                    (67, 174),
                                    (134, 210),
                                    (161, 190),
                                    (145, 148),
                                    (190, 161),
                                    (210, 134),
                                    (174, 67),
                                ],
                            ),
                            (
                                29,
                                [
                                    (69, 162),
                                    (129, 173),
                                    (146, 164),
                                    (141, 141),
                                    (164, 146),
                                    (173, 129),
                                    (162, 69),
                                ],
                            ),
                        ]
                    ],
                )
        self.box("Signal", (0, 32, -99), (38, 5, 8))
        if self.fine:
            self.turn(TRIM, [(27, 160), (36, 160), (36, 155), (27, 155)], 24, loop=True)
            for i in range(8):
                a = i * tau / 8
                self.box("Drive", (164 * cos(a), 36, 164 * sin(a)), (11, 4, 11))

    def berth(self):
        """Recessed hangar with a ribbed roof, runway lights and approach markers."""
        if self.casino:
            self.box(STEEL, (0, -4, -38), (360, 61, 632))
        else:
            self.box(STEEL, (0, -5, -38), (356, 59, 632))
        self.box(DARK, (0, 26, -38), (207, 5, 632))
        if not self.casino:
            self.box("Glass", (0, 79, -365), (204, 110, 8))
        self.box(FACIA, (0, 138, 0), (239, 24, 416))
        for s in (-1, 1):
            self.loft(
                FACIA,
                [
                    [
                        (s * x, h, z)
                        for x, h in [
                            (150, 23),
                            (178, 23),
                            (116, 147),
                            (99, 147),
                            (99, 114),
                            (150, 62),
                        ]
                    ]
                    for z in (-210, 210)
                ],
            )
            self.box(PAINT, (s * 205, 7, -21), (86, 46, 270))
            if self.casino:
                self.box("Glass", (s * 121, 86, 211), (43, 75, 8))
            self.box("Drive", (s * 93, 31, 204), (5, 5, 139))
            self.box("Signal", (s * 145, 28, 265), (11, 9, 11))
            if self.fine:
                for z in range(-180, 211, 39):
                    self.beam(TRIM, (s * 150, 61, z), (s * 99, 115, z), 6, 6)
                    self.box(STEEL, (s * 57, 150, z), (107, 6, 9))
                    self.box("Drive", (s * 95, 114, z), (6, 5, 12))
                for z in range(127, 266, 22):
                    self.box(TRIM, (s * 61, 29, z), (4, 2, 13))
                self.group = "Gallery"
                for z in range(-126, 121, 27):
                    self.box(DARK, (s * 205, 32, z), (66, 7, 15))
                self.group = "ILANDBAY"

    def module(self, key, lo, hi):
        center, size = (lo + hi) / 2, hi - lo
        if key == "ILANDBAY":
            self.berth()
        elif key in ("YILPLTFR2", "ILPLATFM"):
            self.pad()
        elif self.casino:
            super().module(key, lo, hi)
        elif key in ("INODE3", "IGENTOP"):
            Industrial.works(self, key, lo, hi)
            if key == "IGENTOP" and self.fine:
                for s in (-1, 1):
                    for y, z in [(44, 157), (94, 136), (144, 115)]:
                        self.box(DARK, (0, y, s * z), (98, 25, 16))
                        self.box(TRIM, (0, y, s * (z + 8)), (84, 8, 6))
                    self.beam(STEEL, (s * 82, 8, -176), (s * 82, 182, -98), 20, 16)
                    self.beam(STEEL, (s * 82, 8, 176), (s * 82, 182, 98), 20, 16)
                for z in range(-66, 67, 22):
                    self.box(TRIM, (0, 236, z), (56, 5, 9))
                for s in (-1, 1):
                    self.box("Drive", (s * 137, 72, 0), (4, 6, 185))
                    self.box(DARK, (s * 136, -68, 0), (7, 98, 202))
                    for z in range(-85, 86, 17):
                        self.box(PAINT, (s * 140, -68, z), (6, 80, 9))
        elif key == "PIPE":
            self.drum(STEEL, center, 9, 61, axis="x", count=8)
            if self.fine:
                for x in (-24, 24):
                    self.drum(PAINT, (x, 0, 0), 11, 6, axis="x", count=8)
        elif key == "BEACONYEL":
            self.box(DARK, (0, 10, 0), (7, 20, 6))
            self.box("Signal", (0, 25, 0), (12, 14, 8))
        elif key == "IDECK":
            self.loft(
                FACIA,
                [
                    [
                        (x, y, z)
                        for x, y in [
                            (-33, -11),
                            (-12, -30),
                            (53, -30),
                            (53, 22),
                            (-33, 22),
                        ]
                    ]
                    for z in (-75, 75)
                ],
            )
            if self.fine:
                self.box(DARK, (49, -8, 0), (10, 21, 145))
                for z in range(-60, 61, 20):
                    self.box("Drive", (55, -6, z), (3, 6, 11))
                self.box(PAINT, (4, 22, 0), (26, 5, 142))
        elif key == "IRACK":
            self.box(STEEL, center, size)
            if self.fine:
                for z in (-19, 27):
                    self.box(TRIM, (0, 19, z), (7, 38, 5))
        elif key == "IPANEL":
            self.beam(PAINT, (0, 0, 4), (29, 48, 4), 11, 52)
            if self.fine:
                for z in (-15, 4, 23):
                    self.beam(DARK, (5, 0, z), (34, 46, z), 5, 4)
        elif key == "IFLAP":
            self.beam(TRIM, (0, 0, -10), (0, -23, 37), 37, 7)
            self.drum(DARK, (0, 0, -10), 5, 37, axis="x", count=8)
        elif key == "IARRAY":
            self.box("Glass", center, size)
            for x in (-41, 13, 67):
                self.box(TRIM, (x, 0, -29), (4, 6, 136))
        else:
            super().module(key, lo, hi)


def build(measurements, fine, casino=False):
    kit = Sol(fine)
    kit.casino = casino
    for name, kit.origin, kit.matrix, lo, hi in measurements:
        kit.group = name.removeprefix("GAN").removeprefix("ALC")
        kit.module(kit.group, lo, hi)
    return kit


def detail_views(scene, parts, scale, offset, out, name):
    """Cut the plan below the roof, then take an unobstructed pilot's view."""
    from mathutils import Vector
    from tools.studio.starbase_docks import AXES

    bay = next(p for p in parts.values() if "ILANDBAY" in p["key"])

    def position(point):
        world = bay["matrix"] @ point + bay["origin"]
        return Vector(((world - offset) / scale) @ AXES.T)

    camera = scene.camera
    camera.location = position((0, 60, -42))
    camera.rotation_euler = (0, 0, 0)
    camera.data.ortho_scale = 620 / SCALE
    scene.cycles.samples = 32
    base.render(scene, out / "plan.png")
    camera.data.type = "PERSP"
    camera.data.lens = 31
    camera.location = position((0, 75, 290))
    camera.rotation_euler = (
        (position((0, 35, -42)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    base.render(scene, PRIVATE / f"{name}_approach.png")


def plates(name, out):
    from PIL import Image

    for key in ("review", "plan"):
        base.clean_review(out / f"{key}.png")
    for label, views in (
        ("sheet", ("review", "top", "plan", "approach")),
        ("turnaround", ("front", "side", "stern", "port")),
    ):
        page = Image.new("RGB", (3840, 2160))
        for i, view in enumerate(views):
            path = (
                out / f"{view}.png"
                if view in ("review", "plan")
                else PRIVATE / f"{name}_{view}.png"
            )
            with Image.open(path) as image:
                page.paste(
                    image.resize((1920, 1080), Image.Resampling.LANCZOS),
                    (i % 2 * 1920, i // 2 * 1080),
                )
        page.save(out / f"{label}.png")


def worker(name, action):
    if action == "compare":
        specialty.worker(name, action)
        return
    import bpy
    from tools.studio import author

    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)
    out.mkdir(parents=True, exist_ok=True)
    with probe.retail() as entries:
        parts = probe.assemble(entries, spec["reference"])
    modules = list(measure(parts))
    author.make_source(
        spec,
        lambda fine: build(modules, fine, name == "atlantic_casino"),
        {m: 0.63 for m in spec["required_materials"]},
        lambda materials: base.dress(materials, name, palette=PALETTES[name]),
    )
    from tools.studio.starbase_docks import register

    register(name, parts)
    base.station_glass(name)
    scale, offset = paint_decks(parts)
    ref = probe.triangles(parts) / SCALE
    scene = base.stage(ref, probe.VIEWS["hero"], 3840, 128)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    base.render(scene, out / "review.png")
    for key, direction in dict(
        top=(0, 1, 0),
        front=(0, 0, 1),
        side=(1, 0, 0),
        stern=(0, 0, -1),
        port=(-1, 0, 0),
    ).items():
        base.render(base.stage(ref, direction, 1920, 24), PRIVATE / f"{name}_{key}.png")
    base.stage(ref, probe.VIEWS["top"], 3840, 32)
    detail_views(scene, parts, scale, offset, out, name)
    base.prepare_export()
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))


def sheet():
    from PIL import Image, ImageDraw, ImageFont

    height = 72 + 720 * len(probe.VIEWS)
    page = Image.new("RGB", (2560, height * len(STATIONS)), "#101926")
    draw = ImageDraw.Draw(page)
    font = ImageFont.load_default(size=30)
    for row, name in enumerate(STATIONS):
        for col, side in enumerate(("retail", "study")):
            x, y = 1280 * col, height * row
            label = ("Decoded retail reference", "4K remaster")[col]
            draw.text(
                (x + 24, y + 16),
                name.replace("_", " ").title() + "   /   " + label,
                font=font,
            )
            for key in probe.VIEWS:
                with Image.open(PRIVATE / f"{name}_{side}_{key}.png") as frame:
                    page.paste(frame, (x, y + 72))
                draw.text((x + 24, y + 88), key.upper(), font=font, fill="#80c6cb")
                y += 720
    page.save(PRIVATE / "wave28f_venus_sol_stations_compare.png")


def main():
    import argparse
    import subprocess
    from tools.probe import blender_path
    from tools.studio import scrub

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "compare"))
    action = parser.parse_args().action
    PRIVATE.mkdir(parents=True, exist_ok=True)
    for name in PALETTES if action == "build" else STATIONS:
        with (PRIVATE / f"{name}_{action}.log").open("w") as log:
            subprocess.run(
                [
                    blender_path(),
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
                    "--python",
                    __file__,
                    "--",
                    name,
                    action,
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        if action == "build":
            out, _ = library.audited(library.specification(name), library.BUNDLED)
            scrub.clean(out / "source.blend")
            plates(name, out)
    if action == "compare":
        sheet()


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main()

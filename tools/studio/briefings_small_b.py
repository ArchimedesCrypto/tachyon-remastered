"""Small Job Board cards, second set. Render from the project models and portrait rigs.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/briefings_small_b.py
Append -- [STEM ...] [--draft] for individual renders or private framing proofs.
Host Python with Pillow downsamples the private 4K frames to the delivery size.
"""

import argparse
from math import cos, sin, tau
from pathlib import Path
import subprocess
import sys

import bpy
from mathutils import Quaternion
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
# ruff: noqa: E402
from tools.studio import comm_kit, relief, stage, wingmen_portraits
from tools.studio import tns_news_story as cast
from tools.studio import tns_news_extra_b as news
from tools.studio import briefing, celestial, briefings_arena as arena
from tools.studio.briefings_faithful_b import beam, burst, fleet, instance, paint
from tools.studio.briefings_large import ship, flare, drive_color
from tools.studio.briefings_story import sky, craft
from tools.studio.briefings_faithful_a import repaint, sun
from tools.studio.scrub import strip_png_text

OUTPUT = ROOT / "assets/studies/briefings_small_b/r01"
WORK = ROOT / ".local/briefing-review/small_b"


def frame(scene, extent, x, y, width):
    """Fit a 4:3 window in the portrait artist's square coordinate system."""
    camera = scene.camera.data
    camera.lens *= extent / width
    camera.shift_x = (x - extent / 2) / width
    camera.shift_y = (extent / 2 - y) / width


def portrait(scene, sculpt, x, y, width, exposure):
    # The news reliefs use a different optical centre from the comm pilots.
    old = relief.SIZE, relief.CELLS, relief.STEP, relief.place
    try:
        relief.SIZE, relief.CELLS = cast.SIZE, 1280
        relief.STEP = relief.SIZE / relief.CELLS
        relief.place = cast.place
        rig = cast.Rig(scene)
        sculpt(rig)
        if sculpt is cast.rory:
            patch_mesh = bpy.data.objects["Eye patch"]
            patch_mesh.data.materials[0] = paint(
                "Charcoal", (0.014, 0.019, 0.025), 0.06
            )
        elif sculpt is cast.malk:
            rig.lamp((-190, 330, 510), (400, 290, 165), "ffce91", 260, 170, gloss=False)
        frame(scene, cast.SIZE, x, y, width)
        scene.view_settings.exposure = exposure
    finally:
        relief.SIZE, relief.CELLS, relief.STEP, relief.place = old


class FlightPilot(wingmen_portraits.Pilot):
    def seal(self, sheet, label, *args, **kwargs):
        if label == "GalSpan shell":
            x, y = self.p((self.turn, -27))
            disc = sheet.oval(x, y, 6.1 * self.k, 4.5 * self.k)
            sheet.coat((0.018, 0.116, 0.19), 0.38, 0.34, disc)
        super().seal(sheet, label, *args, **kwargs)

    def cabin(self, color):
        super().cabin(color)
        comm_kit.wall(
            self.rig,
            (0.079, 0.093, 0.109),
            17,
            lines=[([(0, y), (896, y)], 3) for y in range(96, 640, 27)],
        )
        for sign in (-1, 1):

            def point(dx, y):
                return (437 + sign * dx, y)

            for offset, width, tint in (
                (0, 90, comm_kit.RUBBER),
                (6, 57, comm_kit.GUNMETAL),
            ):
                strip = comm_kit.stripe(
                    point(208 + offset, 330), point(477 + offset, 601), width
                )
                comm_kit.beam(self.rig, strip, tint, -275 + offset * 2)
            strip = comm_kit.stripe(point(390, 490), point(363, 562), 17)
            panel = relief.Sheet(strip, relief.plane(-235), 3)
            panel.coat((0.008, 0.36, 0.4), 0.15, 0.38, glow=1)
            self.rig.add(panel, "Cabin indicator", 5, head=False, glow=2.5)


def cockpit(scene):
    rig = relief.Rig(scene, -0.38)
    pilot = FlightPilot(rig, 3)
    pilot.origin[:] = (435, 350)
    pilot.k *= 0.74
    pilot.build()
    rig.lamp((90, 560, 310), (420, 460, 100), (0.54, 0.17, 0.87), 185, 200)
    frame(scene, 896, 437, 451, 886)


def council(scene):
    scene.camera.location = (0, -600, 0)
    scene.camera.data.lens = 600 * 36 / 256
    scene.camera.data.clip_end = 2400
    frame(scene, 256, 128, 78, 219)
    news.backdrop(scene, "ONRL", 1024)
    nodes = scene.world.node_tree
    tex = next(n for n in nodes.nodes if n.type == "TEX_IMAGE")
    scale = nodes.nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY_ADD"
    scale.inputs[1].default_value = (1, 0.56, 1)
    scale.inputs[2].default_value = (0, 0.44, 0)
    nodes.links.new(tex.inputs[0].links[0].from_socket, scale.inputs[0])
    nodes.links.new(scale.outputs[0], tex.inputs[0])
    for direction, energy, tint in (
        ((-4, -5, 6), 3.6, (1, 0.84, 0.68)),
        ((3, 3, 2), 5, (0.51, 0.62, 1)),
        ((2, -3, -4), 1.3, (0.61, 0.68, 1)),
    ):
        sun(scene, "Window", direction, energy, tint, 7)
    news.people(scene, "ONRL")
    scene.view_settings.exposure = 0.12


def gate(scene, view, roll, gradient, colors):
    # Reuse the arena projector rig and supply this route only during construction.
    route = ((0.502, 0.49), view, roll, gradient, colors)
    arena.ROUTES["Nebula"] = route
    try:
        arena.transit(scene, "Nebula")
    finally:
        del arena.ROUTES["Nebula"]
    # Let the white throat shine through the wider gaps between housings.
    bank = next(obj for obj in scene.objects if obj.instance_type == "COLLECTION")
    bank.scale *= 1.12
    if view[0] > 1:
        # The nearest projector has a long tapered emitter over the vortex.
        alloy = paint("Emitter", (0.077, 0.075, 0.096), 0.66)
        for x, y, r, tip, length in ((47, -6, 11, 1, 51), (63, -3, 11, 9, 13)):
            bpy.ops.mesh.primitive_cone_add(
                vertices=8, radius1=tip, radius2=r, depth=length
            )
            cone = bpy.context.object
            cone.parent = bank
            cone.location = (x, y, 0)
            cone.rotation_euler.y = tau / 4
            cone.data.materials.append(alloy)
    # Increase the filament contrast relative to the hot core.
    for node in bpy.data.materials["Ion front"].node_tree.nodes:
        if node.type == "TEX_NOISE":
            node.inputs["Scale"].default_value = 14
            node.inputs["Distortion"].default_value = 0.72
        if node.type == "VALTORGB":
            node.color_ramp.elements[2].color = (0.034, 0.012, 0.68, 1)
            node.color_ramp.elements[3].color = (0.0003, 0.0001, 0.001, 1)
    for node in scene.world.node_tree.nodes:
        if node.type == "TEX_NOISE":
            node.inputs["Scale"].default_value = 4.9
        if node.type == "MATH" and node.operation == "MULTIPLY":
            node.inputs[1].default_value = 0.76
    for mat in bpy.data.materials:
        if mat.name.startswith("Signal"):
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    node.inputs["Emission Strength"].default_value *= 0.19
    sun(scene, "Portal bounce", (-0.6, -1, 0.25), 1.8, (0.84, 0.75, 0.91))


def copper(s):
    gate(
        s,
        (0.09, -1, 0.02),
        1,
        (0.55, -0.75, 0.61),
        [
            (0, (0.025, 0.003, 0.001)),
            (0.22, (0.4, 0.12, 0.035)),
            (0.37, (0.12, 0.027, 0.008)),
            (0.66, (0.95, 0.37, 0.099)),
            (0.86, (0.18, 0.029, 0.008)),
            (1, (0.012, 0.001, 0.001)),
        ],
    )


def cobalt(s):
    gate(
        s,
        (1.12, -1, 0.30),
        14,
        (0.92, -0.23, 0.14),
        [
            (0, (0.001, 0.003, 0.038)),
            (0.47, (0.011, 0.036, 0.19)),
            (0.78, (0.099, 0.133, 0.35)),
            (1, (0.33, 0.35, 0.69)),
        ],
    )


def sunset(s):
    gate(
        s,
        (1.31, -1, -0.1),
        -123,
        (-0.58, 0.71, 0.42),
        [
            (0, (0.034, 0.045, 0.009)),
            (0.4, (0.133, 0.175, 0.052)),
            (0.56, (0.57, 0.39, 0.22)),
            (0.74, (3.6, 0.93, 0.22)),
            (1, (1.67, 0.21, 0.009)),
        ],
    )


def exhaust(s, objects, transform=None):
    """Project the GLB exhaust sockets, including the flight instance transform."""
    bpy.context.view_layer.update()
    for obj in objects:
        if obj.name.startswith("anchor.exhaust"):
            point = obj.matrix_world.translation
            if transform is not None:
                point = transform @ point
            uv = world_to_camera_view(s, s.camera, point)
            yield obj.name, uv.x, uv.y


def dogfight(s):
    sky(
        s,
        17,
        (0.69, 0.19, 0.32, 0.28, (0.13, 0.012, 0.26)),
        (0.82, 0.08, 0.19, 0.26, (0.023, 0.055, 0.61)),
        stars=0.49,
    )
    group = fleet("pegasus")
    repaint(
        [o for o in group[0].objects if o.type == "MESH"],
        {"*": ((0.85, 0.65, 0.46), 0.34, 0.78)},
    )
    for x, y, w, roll, depth in (
        (0.534, 0.714, 0.466, -25, 0),
        (0.82, 0.34, 0.32, -24, 13),
        (0.69, 0.15, 0.21, -24, 18),
        (0.19, 0.32, 0.21, -32, 29),
        (0.42, 0.26, 0.14, -30, 39),
        (0.095, 0.86, 0.12, 32, 36),
        (0.21, 0.79, 0.08, 14, 55),
        (0.39, 0.055, 0.083, -33, 36),
    ):
        fighter = instance(s, group, (x, y), w, depth, (10, 16, 6), roll)
        if depth == 0:
            fighter.rotation_quaternion @= Quaternion((0, 1, 0), 0.85)
            bpy.context.view_layer.update()
            lead = fighter.matrix_world.copy()
    burst(s, (0.26, 0.47), 0.4, -8, 1800)
    arena.sparks(s, 37, (0.28, 0.43), (0.175, 0.15), 24)
    for name, x, y in exhaust(s, group[0].objects, lead):
        if name.endswith(".pod"):
            flare(s, x, y, 0.25, 0.21, -20, (4.5, 2.77, 0.37))
            flare(s, x + 0.035, y + 0.021, 0.32, 0.044, -24, (10, 6.6, 1.42), -36)
    briefing.light(s, (0.88, 0.6, 0.34), (1, 0.8, 0.5))
    drive_color((1, 0.55, 0.12), ("Signal",))


def depot(s):
    sky(s, 11, stars=0.16)
    craft(s, "colony_station", (0.51, 0.65), 0.35, (9, -18, 8), 0, 0)
    craft(s, "galspan_station", (0.51, 0.32), 0.29, (10, -18, 13), 0, 5)
    steel = paint("Blue steel", (0.089, 0.112, 0.19))
    silver = paint("Tank bands", (0.48, 0.58, 0.65), 0.7)
    gold = paint("Safety yellow", (0.92, 0.52, 0.036), 0.51)
    lamp = paint("Deck lights", (0.51, 0.72, 1), 0, 2.5)
    # A raised open drum and four smaller silos with inset luminous decks.
    for x, y, r, depth in (
        (0.51, 0.63, 0.166, 0),
        (0.22, 0.32, 0.051, -2),
        (0.32, 0.15, 0.05, -6),
        (0.78, 0.41, 0.041, 6),
        (0.666, 0.49, 0.035, -9),
    ):
        center, span = celestial.plane(s, x, y, depth)
        radius = span * r
        height = 0.15 * span
        hub = stage.item("Habitat", None, s.collection)
        hub.location = center
        hub.rotation_euler.x = 0.34
        large = r > 0.1
        count = 16 if large else 12
        for i in range(count):
            a = tau * i / count
            b = tau * (i + 1) / count
            u, v = radius * cos(a), radius * sin(a)
            w, t = radius * cos(b), radius * sin(b)
            h = height / 2
            beam(
                s.collection,
                (u, v, -h),
                (u, v, h),
                0.35,
                0.35,
                gold if i % 3 == 0 else steel,
            ).parent = hub
            for j in range(7):
                z = height * (j / 6 - 0.5)
                mat = gold if j == 6 and not large else silver if j % 2 == 0 else steel
                beam(s.collection, (u, v, z), (w, t, z), 0.39, 0.32, mat).parent = hub
                if (i + j) % 4 == 0:
                    beam(
                        s.collection, (u, v, z), (w, t, z), 0.41, 0.055, lamp
                    ).parent = hub
        if not large:
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=count, radius=0.97 * radius, depth=height
            )
            tank = bpy.context.object
            tank.parent = hub
            tank.data.materials.append(steel)
            beam(s.collection, (0, depth, -4), center, 0.52, 0.54, steel)
    sun(s, "Dockyard", (-1, -0.4, 1), 4.7, (0.78, 0.85, 1))
    sun(s, "Deck rim", (0.4, 1, 1), 6, (0.75, 0.9, 1))


def refinery(s):
    sky(s, 41, stars=0.08)
    bronze = (0.64, 0.61, 0.54)
    ship(s, "bora_station", 0.34, 0.54, 1.16, (1, -14, 4), 16, bronze)
    ship(s, "orbital_shipyard", 0.79, 0.48, 0.77, (17, -4, 8), 14, bronze, -17)
    ship(s, "colony_station", 0.228, 0.067, 0.681, (9, -12, 12), 12, bronze, -43)
    sun(s, "Foundry", (-0.85, -0.36, 1), 5, (1, 0.86, 0.66))
    sun(s, "Rim", (1, 0.2, 0.56), 3.6, (0.75, 0.81, 1))
    sun(s, "Transfer bridge", (-0.2, -1, 0.53), 2.8, (0.95, 0.95, 1))
    for x, y in ((0.285, 0.57), (0.171, 0.396), (0.431, 0.351)):
        flare(s, x, y, 0.044, 0.045, 0, (11, 7, 1.59), -53)


def cruiser(s):
    sky(s, 35, stars=0.11)
    beam_scale = 0.46
    ship(
        s,
        "bora_cruiser",
        0.506,
        0.508,
        0.682,
        (-13, 17, 4),
        -22,
        (0.18, 0.21, 0.39),
        scale=(beam_scale, 1, beam_scale),
    )
    sun(s, "Glancing blue", (1, 0.1, 0.9), 7, (0.44, 0.58, 1))
    sun(s, "Cold rim", (-1, 0.4, 0.3), 3, (0.48, 0.59, 1))
    drive_color((1, 0.48, 0.03), ("Signal",))
    for anchor in bpy.data.objects["bora_cruiser"].children:
        if anchor.name.startswith("anchor.exhaust"):
            anchor.location.x *= beam_scale
            anchor.location.z *= beam_scale
    for _, x, y in exhaust(s, list(s.objects)):
        flare(s, x, y, 0.14, 0.077, -35, (29, 13, 1.6))
        flare(s, x - 0.046, y - 0.043, 0.224, 0.026, -35, (11, 2.1, 0.025), -36)


SCENES = {
    "JOBNE24T": copper,
    "JOBNE25T": cobalt,
    "JOBNE26T": sunset,
    "JPC_G17": dogfight,
    "JPC_I11": depot,
    "JPC_MALT": lambda s: portrait(s, cast.malk, 516, 325, 861, -0.12),
    "JPC_RORY": lambda s: portrait(s, cast.rory, 512, 324, 865, -0.24),
    "JPICBASE": refinery,
    "JPICBORA": cruiser,
    "JPICTRING": lambda s: portrait(s, cast.lorn, 521, 323, 880, -0.12),
    "JPICTRNG": lambda s: portrait(s, cast.lorn, 521, 323, 880, -0.10),
    "JPIC_HAJ": lambda s: portrait(s, cast.hajd, 514, 323, 862, 0.35),
    "JPIC_LAK": cockpit,
    "JPIC_LOR": lambda s: portrait(s, cast.lorn, 515, 323, 880, -0.10),
    "JPIC_MAL": lambda s: portrait(s, cast.malk, 516, 325, 861, -0.16),
    "JPIC_ONR": council,
}


def render(stem, draft):
    relief._noise.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage.settings(scene, 384 if draft else 3840, 4 if draft else 64, "OPTIX")
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.use_auto_tile = False
    scene.cycles.transparent_max_bounces = 32
    scene.camera.location = (0, -74, 0)
    scene.camera.data.lens = 67
    scene.camera.data.shift_y = 0
    scene.camera.data.clip_end = 1024
    SCENES[stem](scene)
    WORK.mkdir(parents=True, exist_ok=True)
    path = WORK / (stem.lower() + (".draft.png" if draft else ".png"))
    scene.render.filepath = str(path)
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
    if bpy.app.version != (3, 3, 1):
        raise RuntimeError("Use Blender 3.3.1")
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", type=str.upper)
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    )
    for name in args.names or SCENES:
        render(name, args.draft)

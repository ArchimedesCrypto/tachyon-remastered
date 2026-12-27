"""Private intro review with Blender 3.3.1 / OptiX, Pillow and FFmpeg.

Run python -m tools.studio.cinematics_intro_full render, then repeat with finish.
The render command runs plates and movie for all shots or the named subset.
Movie resumes existing frames under .local/cinematics-v2/frames. Move changed
shots out of that cache before re-rendering. Finish verifies the local Bink,
encodes private review files and checks all timestamps and decoded samples.
"""

import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.studio import cinematics_pilot as p  # noqa: E402

OUT = ROOT / ".local/cinematics-v2"
PACK = ROOT / "assets/studies/cinematics_intro/r01"
FPS = 30
END = 936
SAMPLES = 1376640
# Half-open intervals on the original clock. The bridge and orbit share shot 2.
EDITS = (
    (0, 37, "black"),
    (37, 63, "ident"),
    (63, 501, "reveal"),
    (501, 503, "black"),
    (503, 659, "patrol"),
    (659, 704, "attack"),
    (704, 755, "refinery"),
    (755, 864, "impact"),
    (864, 872, "black"),
    (872, 932, "title"),
    (932, END, "black"),
)
HEROES = (55, 184, 486, 533, 684, 731, 834, 915)
MOVIE = OUT / "tachyon_intro_remaster.mp4"


def animate(obj, prop, marks, linear=False):
    for frame, value in marks:
        setattr(obj, prop, value)
        obj.keyframe_insert(prop, frame=2 * frame)
    if linear:
        for curve in obj.animation_data.action.fcurves:
            if curve.data_path == prop:
                for point in curve.keyframe_points:
                    point.interpolation = "LINEAR"


def move(obj, marks, linear=False):
    base = obj.location.copy()
    animate(
        obj,
        "location",
        [(f, base + p.Vector((x, y, z))) for f, x, y, z in marks],
        linear,
    )


def resize(obj, marks):
    base = obj.scale.copy()
    animate(obj, "scale", [(f, base * size) for f, size in marks])


def burst(s, x, y, frame, radius, duration=9):
    before = set(s.objects)
    center, _ = p.explosion(s, (x, y), -29, radius)
    group = p.rig("Impact")
    group.location = center
    p.bpy.context.view_layer.update()
    for obj in set(s.objects) - before - {group}:
        obj.parent = group
        obj.matrix_parent_inverse = group.matrix_world.inverted()
        if obj.type == "LIGHT":
            power = obj.data.energy
            animate(
                obj.data,
                "energy",
                [(frame - 2, 0), (frame, power), (frame + duration, 0)],
            )
    resize(
        group,
        [
            (frame - 2, 0.0001),
            (frame, 1),
            (frame + duration / 2, 0.64),
            (frame + duration, 0.0001),
        ],
    )


def strike(s, start, end, count):
    for i in range(count):
        t = start + (end - start) * (i + 0.5) / count
        sign = 1 if i % 2 else -1
        fighter = p.craft(
            s,
            "kite" if i % 2 else "cutlass",
            (sign * 28, 15, 9),
            sign * 15,
            (0.5, 0.32 + 0.13 * (i % 4)),
            0.21,
            -19 - i,
            6,
            p.GOLD,
        )
        move(
            fighter,
            [(t - 12, -sign * 26, -12, -7), (t, 0, 0, 0), (t + 18, sign * 32, 28, 9)],
            True,
        )
        for j in range(3):
            color = (0.08, 0.86, 1) if i % 2 else (0.25, 1, 0.08)
            bolt = p.billboard([(p.Vector(), 3.4, 0.09)], p.sprite("Plasma", color, 18))
            bolt.rotation_euler.y = -sign * 0.28
            t0 = t + j * 1.7 - 6
            move(
                bolt,
                [(t0, -sign * 22, -32, -8 + i), (t0 + 7, sign * 22, -32, 4 + i)],
                True,
            )


def siege(s):
    p.sky(
        s,
        [((-0.03, 0.98), 0.44, (1, 0.27, 0.02), (0.28, 0.008, 0.001), 1, 0.33)],
        21,
        1.1,
        (0.045, 0.032, 0.027),
    )
    p.key(s, (0.4, -0.72, 0.5), (1, 0.86, 0.7), 4.4)
    p.key(s, (-0.95, 0.45, 0.25), (1, 0.22, 0.04), 2.3, 6)


def attack(s):
    siege(s)
    p.briefing.place(s, *p.bastion(), (0.02, -1, -0.16), 0, (0.49, 0.57), 0.54, 40)
    p.craft(s, "bora_station", (0.3, -1, 0.23), 8, (0.73, 0.51), 0.2, 92)
    p.rocks(
        s,
        659,
        [
            (0.17 + i * 0.043, 0.37 + 0.03 * (i % 3), 0.018 + i % 4 * 0.009, i)
            for i in range(16)
        ],
    )
    strike(s, 659, 704, 4)
    for i, t in enumerate((664, 675, 684, 694, 701)):
        burst(s, 0.36 + i * 0.081, 0.44 + (i % 2) * 0.16, t, 0.024)
    move(s.camera, [(659, 0, -4, 0), (704, 0, 2, 0)], True)


def refinery(s):
    siege(s)
    p.craft(s, "galspan_station", (-0.74, -1, -0.26), -12, (0.25, 0.21), 0.9, 24)
    p.craft(s, "alpha_starbase", (0.2, -1, -0.17), 12, (0.91, 0.4), 0.36, 86)
    p.rocks(s, 717, [(0.12 * i, 0.06 + i % 3 * 0.06, 0.09, -12 + i) for i in range(12)])
    move(s.camera, [(704, -10, 2, -5), (731, 3, 12, 0), (755, 20, 16, 4)], True)
    strike(s, 704, 760, 5)
    burst(s, 0.36, 0.42, 723, 0.068)
    burst(s, 0.65, 0.36, 732, 0.033)


def impact(s):
    p.intro_shot4(s)
    move(s.camera, [(755, -4, -39, 1), (834, 0, 0, 0), (864, 2, 13, -1)], True)
    rock = next(
        o for o in s.objects if not o.parent and o.name.startswith("asteroid_grey")
    )
    animate(
        rock,
        "delta_rotation_euler",
        [(755, (-1.2, 0.9, 0)), (834, (0, 0, 0)), (864, (0.5, -0.3, 0))],
        True,
    )
    for obj in list(s.objects):
        if obj.name.startswith(("Fireball", "Blast ", "Lens streak", "Sparks")):
            if obj.type == "LIGHT":
                animate(
                    obj.data, "energy", [(830, 0), (834, obj.data.energy), (852, 0)]
                )
            else:
                center = sum((v.co for v in obj.data.vertices), p.Vector()) / len(
                    obj.data.vertices
                )
                obj.data.transform(p.Matrix.Translation(-center))
                obj.location = center
                resize(obj, [(829, 0.0001), (834, 1), (845, 0.68), (856, 0.0001)])
    strike(s, 755, 849, 7)
    burst(s, 0.52, 0.48, 768, 0.12, 12)
    burst(s, 0.33, 0.56, 789, 0.033)
    burst(s, 0.49, 0.28, 811, 0.042)


def pilot(s):
    """Seat, pressure suit and a reflective face shield in the telemetry light."""
    seat = p.rig("Watch station")
    kit = p.Slip(238)
    kit.group = "Harness"
    kit.box("Slate", (0, 0.36, -0.3), (1.24, 0.24, 1.67), 0.1)
    for sign in (-1, 1):
        kit.beam(
            "Bulkhead",
            (0.55 * sign, 0.22, -1),
            (0.42 * sign, 0.21, 0.46),
            0.15,
            0.24,
            0.04,
        )
        kit.box("Trim", (sign * 0.49, 0.24, -0.2), (0.08, 0.44, 0.15), 0.012)
        kit.drum("Slate", (sign * 0.29, -0.15, 0.27), 0.17, 0.1, "x", 0.016)
        kit.drum("Trim", (sign * 0.35, -0.15, 0.27), 0.1, 0.025, "x", 0.01)
    kit.drum("Trim", (0, -0.12, -0.07), 0.31, 0.1, "z", 0.02)
    kit.box("Slate", (0, 0.14, -2.25), (1.3, 0.96, 2.95), 0.1)
    for i in range(6):
        kit.box("Trim", (0, -0.36, -0.96 - i * 0.13), (0.8, 0.08, 0.04), 0.012)
    p.realize(kit, seat)
    suit = p.satin("Pressure suit", (0.045, 0.081, 0.11))
    shell = p.satin("Ceramic", (0.42, 0.45, 0.49))
    visor = p.metal("Faceplate", (0.002, 0.012, 0.014), (0.01, 0.06, 0.05), rough=0.14)
    for pos, size, mat in [
        ((0, -0.1, -0.61), (0.47, 0.33, 0.62), suit),
        ((0, -0.15, 0.27), (0.31, 0.33, 0.37), shell),
        ((0, -0.27, 0.29), (0.302, 0.302, 0.23), visor),
        *(((sign * 0.43, -0.12, -0.53), (0.17, 0.22, 0.39), suit) for sign in (-1, 1)),
    ]:
        p.bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32)
        obj = p.bpy.context.object
        obj.parent, obj.location, obj.scale = seat, pos, size
        obj.data.materials.append(mat)
        p.bpy.ops.object.shade_smooth()
    seat.location = (0, -70, -0.24)
    move(
        seat,
        [
            (185, 2.5, 0, -0.7),
            (220, 0.35, -0.9, -0.05),
            (262, -0.28, -0.28, 0),
            (294, 0, 0, 0),
            (342, -0.5, 10, 0),
        ],
    )
    animate(
        seat,
        "rotation_euler",
        [
            (190, (0, 0, 3.14)),
            (250, (0, 0, 1.52)),
            (300, (0, 0, 0.22)),
            (335, (0, 0, 0)),
        ],
    )
    p.spot(s, (1, -72, 0.5), (0, -70, 0), (0.13, 1, 0.39), 18, 1.6)
    p.spot(s, (-1, -68, 2), (0, -70, 0), (0.58, 0.76, 1), 55, 2.4)


def reveal(s):
    before = set(s.objects)
    p.intro_shot2(s)
    objects = set(s.objects) - before
    escort = s.objects["Escort"]
    gate = s.objects["Hypergate"]
    field = s.objects["Transit field"]
    animate(field, "rotation_euler", [(63, (0, 0, 0)), (251, (0, -4, 0))], True)
    move(gate, [(63, -8, 0, 0), (184, 0, 0, 0), (251, 46, 0, 0)])
    move(
        escort,
        [
            (90, -39, -12, -19),
            (120, -6, -6, -5),
            (145, 36, 19, 3),
            (146, -49, -12, -8),
            (184, 0, 0, 0),
            (226, 61, 45, 3),
        ],
        True,
    )
    # Reset outside the field of view between the two flybys.
    animate(escort, "hide_render", [(144.5, False), (145, True), (146, False)])
    for obj in escort.children_recursive:
        animate(obj, "hide_render", [(144.5, False), (145, True), (146, False)])
    for i in range(2):
        ship = p.craft(
            s,
            "kite",
            (-0.64, 0.8, 0.26),
            8,
            (0.48, 0.4 + 0.17 * i),
            0.14,
            22 + 5 * i,
            8,
            p.AZURE,
        )
        move(
            ship,
            [
                (94 + i * 6, -35, -8, -7),
                (120 + i * 6, 0, 0, 0),
                (155 + i * 6, 42, 25, 11),
            ],
            True,
        )
    cabin = p.rig("Bridge pullback")
    for obj in objects:
        if not obj.parent and obj not in (escort, gate) and obj.type != "LIGHT":
            obj.parent = cabin
    move(
        cabin,
        [
            (130, -3, -2, -3),
            (184, 0, 0, 0),
            (255, 1.1, 0, 0.3),
            (300, 1.8, 0, 0.4),
            (344, 1, 10, 0),
        ],
    )
    pilot(s)
    # A travelling hull member occludes the switch from bridge to exterior lighting.
    interior = set(s.objects) - before
    for obj in interior:
        animate(obj, "hide_render", [(348, False), (348.5, True)])
    p.intro_shot1(s)
    p.craft(s, "sol_starbase", (0.26, -1, 0.07), 0, (0.25, 0.51), 0.23, 130)
    for obj in set(s.objects) - before - interior:
        animate(obj, "hide_render", [(348, True), (348.5, False)])
    animate(
        s.objects["Transit field.001"],
        "rotation_euler",
        [(348, (0, 0, 0)), (501, (0, -3.5, 0))],
        True,
    )
    move(
        s.camera,
        [
            (348, 0, 0, 0),
            (348.5, -9, 63, -4),
            (395, -6, 39, -2),
            (486, 0, 0, 0),
            (501, 1, -5, 0),
        ],
    )
    wall = p.Slip(343)
    wall.group = "Outer port"
    wall.box("Bulkhead", (0, 0, 0), (2.08, 0.2, 4), 0.035)
    for i in range(7):
        x = (i - 3) * 0.29
        for j in range(-2, 3):
            z = j * 0.62 + (i % 2) * 0.21
            wall.box("Slate", (x, 0.13, z), (0.28, 0.12, 0.61), 0.012)
            wall.box("Casting", (x, 0.19, z + 0.08), (0.26, 0.035, 0.38), 0.009)
            for k in range(4):
                wall.box(
                    "Void", (x, 0.19, z - 0.16 - 0.032 * k), (0.17, 0.02, 0.014), 0.004
                )
    for sign in (-1, 1):
        wall.box("Trim", (sign * 0.62, 0.22, 0), (0.09, 0.09, 3.8), 0.014)
        for j in range(-2, 3):
            wall.box(
                "Sodium", (sign * 0.62, 0.27, 0.28 * j), (0.012, 0.012, 0.105), 0.004
            )
    root = p.rig("Passing hull")
    p.realize(wall, root)
    lamp = p.bpy.data.lights.new("Service light", "POINT")
    lamp.color = (0.52, 0.72, 1)
    light = p.stage.item(lamp.name, lamp, s.collection)
    light.parent = root
    light.location = (-0.5, 0.95, 0.74)
    animate(lamp, "energy", [(332, 0), (340, 14), (355, 14), (362, 0)])
    root.parent = s.camera
    root.rotation_euler.x = 1.57079633
    animate(
        root,
        "location",
        [(326, (4, 0, -3)), (348, (0, 0, -3)), (367, (-4, 0, -3))],
        True,
    )


# Original single-stroke display lettering. Each digit pair is a grid coordinate.
GLYPHS = {
    "A": "004980 2464",
    "C": "891908011080",
    "E": "89090080 0454",
    "F": "890900 0454",
    "G": "891908011070818444",
    "H": "0900 0484 8980",
    "I": "4940",
    "L": "090080",
    "N": "00098089",
    "O": "190801107081887919",
    "P": "00097988857404",
    "R": "00097988857404 4480",
    "S": "89190806157583817000",
    "T": "0989 4940",
    "V": "094089",
    "Y": "094489 4440",
}


def lettering(word, width, height, z, weight, color, power, start, duration):
    root = p.rig(word)
    step = width / (len(word) - 0.2)
    mat = p.lamp(word, color, power)
    for i, letter in enumerate(word):
        if letter == " ":
            continue
        for path in GLYPHS[letter].split():
            curve = p.bpy.data.curves.new(letter, "CURVE")
            curve.dimensions = "3D"
            curve.bevel_depth, curve.bevel_resolution = weight, 4
            curve.use_fill_caps = True
            stroke = curve.splines.new("POLY")
            stroke.points.add(len(path) // 2 - 1)
            for index, point in enumerate(stroke.points):
                x, y = map(int, path[2 * index : 2 * index + 2])
                point.co = (
                    step * (i + x / 10) - width / 2,
                    0,
                    height * (y / 9 - 0.5) + z,
                    1,
                )
            obj = p.stage.item(letter, curve, p.bpy.context.scene.collection)
            obj.parent = root
            curve.materials.append(mat)
            delay = 0.5 * (i % 4)
            animate(
                curve,
                "bevel_factor_end",
                [(start + delay, 0), (start + duration + delay, 1)],
            )
    return root


def ident(s):
    name = lettering("NOVALOGIC", 19, 1.55, 0.8, 0.057, (0.79, 0.89, 1), 2, 38, 10)
    sub = lettering("PRESENTS", 11, 0.61, -1.36, 0.033, (0.61, 0.78, 1), 1.6, 43, 8)
    for obj in (name, sub):
        animate(obj, "scale", [(37, (2.1, 1, 0.012)), (51, (1, 1, 1))])
    streak = p.billboard(
        [(p.Vector((0, -1, 0.8)), 35, 0.46)], p.sprite("Sweep", (0.62, 0.72, 1), 5)
    )
    resize(streak, [(37, 0.02), (42, 1), (51, 0.0001)])


def title(s):
    name = lettering("TACHYON", 29, 3.48, 0.54, 0.22, (0.52, 0.89, 1), 4.5, 872, 14)
    subtitle = lettering(
        "THE FRINGE", 26.6, 0.72, -2.74, 0.046, (0.58, 0.86, 1), 1.8, 888, 7
    )
    resize(name, [(872, 1.15), (891, 1), (932, 0.98)])
    resize(subtitle, [(888, 2.5), (899, 1)])
    line = p.billboard(
        [(p.Vector((0, 0, -1.92)), 31, 0.08)], p.sprite("Edge", (0.32, 0.78, 1), 5)
    )
    resize(line, [(882, 0.001), (898, 1)])
    glint = p.billboard(
        [(p.Vector(), 7, 0.82)], p.sprite("Glint", (0.38, 0.74, 1), 9, 0.38)
    )
    move(glint, [(873, -25, -0.6, 0.5), (899, 25, -0.6, 0.5)], True)


def render(key, mode):
    import bpy
    from tools.studio import intro_pilot, stage

    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use the host command for isolated background rendering")
    if key == "patrol":
        scene = intro_pilot.build(False)
        # Evaluate the pilot's 15 fps F-curves at half-frame intervals.
        scene.render.frame_map_old = 100
        scene.render.frame_map_new = 200
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        stage.settings(scene, 2880, 64, "OPTIX")
        scene.view_settings.exposure = -0.4
        camera = scene.camera
        camera.location = (0, -74, 0)
        camera.data.lens, camera.data.shift_y, camera.data.clip_end = 67, 0, 2000
        camera.data.clip_start = 0.05
        bpy.context.view_layer.update()
        globals()[key](scene)
    r = scene.render
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_auto_tile = False
    scene.cycles.max_bounces = 3
    scene.cycles.transparent_max_bounces = 48
    r.fps = FPS
    r.image_settings.compression = 10
    start, stop = next((a, b) for a, b, name in EDITS if name == key)
    if mode == "draft":
        r.resolution_percentage = 16
        scene.cycles.samples = 3
        for frame in sorted(
            set(HEROES) | {75, 120, 213, 252, 296, 330, 348, 365, 390, 440}
        ):
            if not start <= frame < stop:
                continue
            scene.frame_set(2 * frame)
            r.filepath = str(OUT / f"draft_{frame}.png")
            bpy.ops.render.render(write_still=True)
    elif mode == "movie":
        scene.cycles.samples = 12
        r.resolution_percentage = 50
        r.use_persistent_data = True
        r.use_overwrite = False
        scene.frame_start, scene.frame_end = 2 * start, 2 * stop - 1
        r.filepath = str(OUT / "frames/####")
        for node in scene.node_tree.nodes:
            if node.type == "GLARE":
                node.quality = "LOW"
                node.size = 6
        bpy.ops.render.render(animation=True)
    else:
        scene.cycles.samples = 64
        for index, frame in enumerate(HEROES, 1):
            if start <= frame < stop:
                scene.frame_set(frame * 2)
                r.filepath = str(OUT / f"cut_{index:02}.png")
                bpy.ops.render.render(write_still=True)


def publish(index):
    from PIL import Image

    PACK.mkdir(exist_ok=True, parents=True)
    name = f"cut_{index:02}.png"
    with Image.open(OUT / name) as image:
        if image.size != (2880, 2160):
            raise ValueError(name)
        Image.frombytes("RGB", image.size, image.convert("RGB").tobytes()).save(
            PACK / name
        )


def probe(path):
    import json

    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_frames",
                "-show_entries",
                "stream=codec_name,width,height,time_base,sample_rate,channels,r_frame_rate:"
                "frame=media_type,pts,nb_samples",
                "-of",
                "json",
                path,
            ]
        )
    )


def verify(path, source=False):
    """Check every decoded picture and audio block against the common zero."""
    from fractions import Fraction

    data = probe(path)
    video, audio = data["streams"]
    fps = 15 if source else FPS
    expected = ("binkvideo", 640, 480) if source else ("h264", 1440, 1080)
    if (video["codec_name"], video["width"], video["height"]) != expected:
        raise ValueError(video)
    if Fraction(video["r_frame_rate"]) != fps or (
        audio["sample_rate"],
        audio["channels"],
    ) != ("22050", 2):
        raise ValueError(data["streams"])
    frames = samples = 0
    for frame in data["frames"]:
        if frame["media_type"] == "video":
            if frame["pts"] * Fraction(video["time_base"]) * fps != frames:
                raise ValueError(f"Picture discontinuity at {frames}")
            frames += 1
        else:
            # One Bink packet can decode to multiple blocks. Only its first block
            # carries the packet timestamp. Count all subsequent samples in order.
            if source and samples and "pts" not in frame:
                samples += frame["nb_samples"]
                continue
            if frame["pts"] * Fraction(audio["time_base"]) * 22050 != samples:
                raise ValueError(f"Audio discontinuity at {samples}")
            samples += frame["nb_samples"]
    if (frames, samples) != (END * fps // 15, SAMPLES):
        raise ValueError((frames, samples))
    print(path.name, frames, "pictures,", samples, "samples per channel")


def audio_bytes(path):
    return subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-f", "f32le", "-"]
    )


def mux(source):
    from PIL import Image

    frames = OUT / "frames"
    black = Image.new("RGB", (1440, 1080))
    for start, stop, key in EDITS:
        for n in range(2 * start, 2 * stop):
            path = frames / f"{n:04}.png"
            if key == "black":
                black.save(path)
            elif not path.is_file():
                raise FileNotFoundError(path)
    # Dissolve the ident over the first incoming stars. No extra frames at the join.
    effects = [
        "[0:v][2:v]blend=all_expr='A+(B-A)*max(0,min(1,(141-N)/15))':enable='between(n,126,139)'"
    ]
    for direction, start, length in (
        ("out", 492, 9),
        ("in", 503, 6),
        ("out", 850, 14),
        ("out", 922, 10),
    ):
        effects.append(
            f"fade=t={direction}:s={2 * start}:n={2 * length}:enable='between(n,{2 * start},{2 * (start + length) - 1})'"
        )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-framerate",
            "30",
            "-i",
            frames / "%04d.png",
            "-i",
            source,
            "-framerate",
            "30",
            "-i",
            frames / "0125.png",
            "-filter_complex",
            ",".join(effects) + ",format=yuv420p[v]",
            "-map",
            "[v]",
            "-map",
            "1:a:0",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "15",
            "-c:a",
            "pcm_f32le",
            "-movie_timescale",
            "22050",
            "-movflags",
            "+faststart",
            MOVIE,
        ],
        check=True,
    )


def sheet(source):
    from PIL import Image, ImageDraw, ImageFont

    marks = sorted(
        {a for a, _, _ in EDITS}
        | {b - 1 for _, b, _ in EDITS}
        | set(HEROES)
        | {120, 263, 330, 395, 646, 768, 890}
    )
    canvas = Image.new("RGB", (1312, 520 * len(marks) + 60), "#0b111c")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("arial.ttf", 22)
    for col, (path, label) in enumerate(
        ((source, "Retail  /  15 fps"), (MOVIE, "Remaster  /  30 fps"))
    ):
        x = 10 + col * 652
        draw.text((x, 14), label, font=font, fill="#eef6ff")
        select = "+".join(f"eq(n\\,{n * (col + 1)})" for n in marks)
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                path,
                "-an",
                "-vf",
                f"select={select},scale=640:480:flags=lanczos",
                "-fps_mode",
                "passthrough",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        size = 640 * 480 * 3
        if len(raw) != len(marks) * size:
            raise ValueError("Missing review frames")
        for i, n in enumerate(marks):
            y = 60 + 520 * i
            image = Image.frombytes("RGB", (640, 480), raw[size * i : size * (i + 1)])
            key = next(k for a, b, k in EDITS if a <= n < b)
            if col and n in HEROES:
                with Image.open(PACK / f"cut_{HEROES.index(n) + 1:02}.png") as plate:
                    image = plate.resize((640, 480), Image.Resampling.LANCZOS)
                key += "    /    4K plate"
            canvas.paste(image, (x, y))
            draw.text(
                (x, y + 484),
                f"{n * (col + 1):04}    {n / 15:06.3f} s    {key}",
                font=font,
                fill="#8addec",
            )
    canvas.save(OUT / "tachyon_intro_full_compare.png")


def finish():
    from tachyon.inventory import locate

    source = locate() / "tachyon.bik"
    verify(source, True)
    mux(source)
    verify(MOVIE)
    if audio_bytes(source) != audio_bytes(MOVIE):
        raise ValueError("Audio changed during mux")
    print("All float samples identical, zero offset throughout.")
    sheet(source)


def launch(key, mode):
    from tools.probe import blender_path

    with (OUT / f"intro_{key}_{mode}.log").open("w") as log:
        subprocess.run(
            [
                str(blender_path()),
                "-b",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "-P",
                __file__,
                "--",
                mode,
                key,
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )


if __name__ == "__main__":
    if p.bpy:
        mode, key = sys.argv[sys.argv.index("--") + 1 :]
        render(key, mode)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument(
            "mode", choices=("draft", "movie", "plates", "render", "finish")
        )
        parser.add_argument("keys", nargs="*")
        args = parser.parse_args()
        OUT.mkdir(exist_ok=True, parents=True)
        if args.mode == "finish":
            finish()
        else:
            for key in args.keys or [k for _, _, k in EDITS if k != "black"]:
                for mode in (
                    ("plates", "movie") if args.mode == "render" else (args.mode,)
                ):
                    launch(key, mode)
                    if mode == "plates":
                        for index, frame in enumerate(HEROES, 1):
                            if any(
                                a <= frame < b and name == key for a, b, name in EDITS
                            ):
                                publish(index)

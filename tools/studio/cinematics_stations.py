"""Private station studies. python -m tools.studio.cinematics_stations all draft|plates|reference|movie|sheet

SEN distances follow cinematics_v2. Camera cuts, moves and pauses are script
times, not measured game playback. Socket registration in the scripted world,
lens, linear interpolation and undamped targeting are staging estimates.
"""

import argparse
from pathlib import Path
import subprocess
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.studio import cinematics_v2 as v, ocf_probe as probe  # noqa: E402
from tools.studio.parts import Kit  # noqa: E402

OUT = v.OUT
PACK = v.STUDIES / "cinematics_stations/r01"
FPS = 30
# SEN, study, player, hero time, world origin of the runway, outward yaw,
# local player offset (non-world commands), lens.
SHOTS = {
    "alpha_leave": (
        "SBNE01LE",
        "alpha_starbase",
        "kite",
        10.8,
        (1066, 186, -4810),
        90,
        (0, 0, 0),
        46,
    ),
    "alpha_dock": (
        "SBNE01DO",
        "alpha_starbase",
        "sable",
        14.5,
        (901, 186, -4710),
        0,
        (0, 0, 0),
        31,
    ),
    "bora_leave": (
        "SBBO01LE",
        "bora_station",
        "cutlass",
        2.8,
        (-365, 13, -540),
        216,
        (0, 0, 0),
        48,
    ),
    "bora_dock": (
        "SBBO01DO",
        "bora_station",
        "cutlass",
        8,
        (-364, 6, -573),
        216,
        (0, -21, 16),
        22,
    ),
    "galspan_leave": (
        "SBGA01LE",
        "galspan_station",
        "pegasus",
        3,
        (-19, 212, 200),
        45,
        (0, 11, -12),
        37,
    ),
    "galspan_dock": (
        "SBGA01DO",
        "galspan_station",
        "pegasus",
        8.9,
        (23, 212, 242),
        45,
        (0, 0, 0),
        63,
    ),
    "frontier_leave": (
        "SBFR01LE",
        "frontier_starbase",
        "kite",
        3.5,
        (-74, -1055, -1065),
        0,
        (0, 98, 0),
        22,
    ),
    "mystery_leave": (
        "SBMY01LE",
        "mystery_starbase",
        "sable",
        2.9,
        (0, 214, 112),
        0,
        (0, -214, -112),
        42,
    ),
    "sol_dock": ("SBEA01DO", "sol_starbase", "kite", 13, (0, 0, 30), 0, (0, 0, 0), 46),
}
MONTAGE = (
    "sol_dock",
    "alpha_dock",
    "bora_dock",
    "galspan_dock",
    "frontier_leave",
    "mystery_leave",
)
MODELS = dict(kite="ORION", sable="WASP", cutlass="CUTLESS", pegasus="PEGASUS")
# Cross sections in the DOCK socket frame. Half-width, deck, soffit,
# first and last station along the inward axis. Sol opens to starboard.
BAYS = dict(
    N=(69, -17, 24, 96, 271),
    B=(60, -27, 29, 46, 302),
    G=(28, -1, 49, 6, 174),
    F=(61, -19, 22, 76, 269),
    M=(112, -25, 86, 104, 420),
    E=(37, -13.5, 13, 14, 215),
)


class BoraArrival:
    """Alias the second FRAME_04 group to the unused group name at string
    index 32 (the WAV name). Both blocks survive probe.config's dict conversion.
    The two destinations are identical. Treat the second as a thrust revision.
    """

    def __init__(self, entry):
        self.entry = entry
        self.name, self.size, self.fields = entry.name, entry.size, entry.fields

    def read(self, offset, size):
        data = bytearray(self.entry.read(offset, size))
        if offset != 20 or self.size != 1726:
            raise ValueError("Unknown Bora arrival layout")
        data[4 + 8 * 8] ^= 8 ^ 32
        return data


def decode(entries, key):
    name = SHOTS[key][0]
    entry = entries[name + ".SEN"]
    script = probe.config(BoraArrival(entry) if key == "bora_dock" else entry)
    if key == "bora_dock":
        revision = script.pop("BORADOCK.WAV")
        if revision[:-1] != script["FRAME_04"]:
            raise ValueError("Conflicting arrival moves")
        script["FRAME_04"] = revision
    parts = probe.assemble(entries, "SBASE_" + name[2] + ".OCF")
    (dock,) = (d for d in parts.values() if "DOCK" in d["fields"])
    socket = dock["sockets"][dock["fields"]["DOCK"][0]]
    basis = dock["matrix"] @ probe.rotation((180 if name[2] == "G" else 0, 0, 0))
    return script, parts, socket, basis


def duration(script):
    return sum(
        f.get("TIME", [0])[0] + f.get("PAUSE", [0])[0]
        for f in v.rows(script, "CAMERA_FRAME_")
    )


def pose(key, script, t):
    name, _, _, _, origin, yaw, offset, lens = SHOTS[key]
    world = probe.rotation((-yaw, 0, 0))

    def local(x):
        return world @ (np.array(x[:3]) / 10 - origin)

    init = dict(script["INIT"])
    frames = v.rows(script, "FRAME_")
    force = frames[0].get("PLAYER_FORCETO")
    if force or "PLAYER_POS_W" in init:
        start = local(force or init["PLAYER_POS_W"])
        angles = list((force or [])[3:] or init.get("PLAYER_ANGLE_W", [yaw - 90, 0, 0]))
        angles[0] -= yaw
    else:
        start = np.array(init["PLAYER_POS"]) / 10 + offset
        angles = list(init["PLAYER_ANGLE"])
        if name[2] == "G":
            start[2] = -init["PLAYER_POS"][2] / 10 + offset[2]
            angles[0] -= 180
    for f in frames:
        if "PLAYER_MOVETO_W" in f:
            f["pos"] = local(f["PLAYER_MOVETO_W"])
        if "PLAYER_MOVETO" in f:
            move = np.array(f["PLAYER_MOVETO"]) / 10
            if name[2] == "G":
                move[2] *= -1
            f["pos"] = move + offset
        if "PLAYER_ROTATE_W" in f:
            f["rot"] = np.array(f["PLAYER_ROTATE_W"]) - [yaw, 0, 0]
        elif "PLAYER_ROTATE" in f:
            f["rot"] = np.array(f["PLAYER_ROTATE"]) - [
                180 if name[2] == "G" else 0,
                0,
                0,
            ]
    pos = v.track(frames, t, "pos", start)
    rotation = v.track(frames, t, "rot", angles, True)
    thrust = v.track(frames, t, "PLAYER_THRUST", [50])[0]
    cam = init["CAMERA"]
    aim = cam[3:6] or [0, 0, 0]
    target = "PLAYER"
    for f in v.rows(script, "CAMERA_FRAME_"):
        cam = f.get("CUT", cam)
        dest = f.get("MOVETO", f.get("MOVE TO", cam))
        target = f.get("TARGET", [target])[0]
        if len(cam) >= 6:
            aim = cam[3:6]
        end = f.get("AIM", dest[3:6] if len(dest) >= 6 else aim)
        length = f["TIME"][0]
        if t < length:
            u = t / length
            eye = local(cam) * (1 - u) + local(dest) * u
            angle = aim + (np.array(end) - aim + 180) % 360 * u - 180 * u
            break
        t -= length
        cam, aim = dest, end
    else:
        eye, angle = local(cam), aim
    # Bora's free-camera pitch is depression from horizontal. Its camera
    # stays above the descending ship on both sides of the 6.7 s cut.
    if key == "bora_dock":
        angle = np.array(angle) * [1, -1, 1]
    look = pos if target == "PLAYER" else eye + world @ probe.rotation(angle)[:, 2]
    if name[2] == "F":
        slope = probe.rotation((0, -14, 0))
        center = np.array([0, 0, -198])
        pos, eye, look = [
            center + slope @ (point - center) for point in (pos, eye, look)
        ]
        rotation[1] -= 14
    return pos, rotation, thrust, eye, look, lens


if v.p.bpy:
    import bpy
    from mathutils import Matrix
    from tools.studio import stage


def runway(scene, code):
    w, lo, hi, front, back = BAYS[code]
    k = Kit(True)
    box = k.box
    rng = np.random.default_rng(ord(code))
    count = round((back - front) / 12)
    pitch = (back - front) / count
    cols = round(w / 5)
    step = 2 * w / cols
    mid = (lo + hi) / 2
    box("ink", (0, (front + back) / 2, lo - 0.35), (2 * w, back - front, 0.5))
    for i in range(count):
        y = front + (i + 0.5) * pitch
        for j in range(cols):
            x = -w + (j + 0.5) * step
            box(
                rng.choice(["nickel", "slate", "iron"]),
                (x, y, lo),
                (step - 0.085, pitch - 0.09, 0.19),
                0.055,
            )
            for s in (-1, 1):
                box(
                    "ink",
                    (x + s * (step / 2 - 0.5), y - 5, lo + 0.1),
                    (0.38, 0.18, 0.02),
                )
            if (i + j) % 4 == 0:
                for slot in range(5):
                    box(
                        "ink",
                        (x, y + 3 + slot * 0.3, lo + 0.1),
                        (step * 0.48, 0.16, 0.025),
                    )
        box("ivory", (0, y, lo + 0.12), (0.34, pitch * 0.62, 0.03))
        for s in (-1, 1):
            x = s * w * 0.59
            box("ochre", (x, y, lo + 0.12), (0.26, pitch - 0.08, 0.035))
            box("ink", (x + s * 2, y, lo + 0.13), (2.3, pitch - 0.08, 0.04))
            for slot in range(5):
                box(
                    "ochre",
                    (x + s * 2, y + (slot - 2) * pitch / 5, lo + 0.16),
                    (2.12, 1, 0.035),
                    yaw=s * 0.46,
                )
            x = s * w * 0.78
            box("ink", (x, y, lo + 0.16), (2.4, 7, 0.27), 0.1)
            box("amber", (x, y, lo + 0.3), (1.4, 5, 0.1), 0.04)
            box("iron", (s * w * 0.49, y, hi), (4, pitch, 0.65))
            box("white", (s * w * 0.49, y, hi - 0.41), (2.1, pitch * 0.76, 0.25))
            if code == "E" and s == 1 and y > 47:
                continue
            box("slate", (s * (w + 0.5), y, mid), (1, pitch - 0.1, hi - lo))
            box("iron", (s * (w - 0.6), y - pitch / 2, mid), (1.55, 1.5, hi - lo), 0.15)
            for z in np.arange(lo + 3, hi - 2, 6):
                box("nickel", (s * (w - 0.12), y, z), (0.3, pitch - 2, 5.8), 0.09)
                for slot in range(4):
                    box(
                        "ink", (s * (w - 0.29), y + 2, z + slot * 0.34), (0.05, 3, 0.18)
                    )
            box("white", (s * (w - 0.4), y, lo + 2), (0.35, 6, 0.55))
        if i % 2 == 0:
            v.p.spot(
                scene,
                (-w * 0.23, y, hi - 1),
                (0, y, lo),
                (0.57, 0.76, 1),
                12 * (hi - lo) ** 2,
                14,
            )
            for s in (-1, 1):
                v.p.spot(
                    scene,
                    (s * w * 0.78, y, lo + 1),
                    (s * w * 0.5, y, lo),
                    (1, 0.47, 0.14),
                    1600,
                    5,
                )
    box("iron", (0, (front + back) / 2, hi + 0.6), (2 * w, back - front, 1))
    for s in (-1, 1):
        box("slate", (s * w * 0.5, back, mid), (w - 0.3, 3, hi - lo), 0.25)
        for j in range(6):
            box(
                "iron",
                (s * w * 0.5, back - 1.6, lo + (j + 0.5) * (hi - lo) / 6),
                (w - 2, 1, (hi - lo) / 6 - 0.5),
                0.15,
            )
        box("amber", (s * 1.5, back - 2.2, mid), (0.5, 0.25, hi - lo - 3))
    if code == "E":
        # Side apron continuing the runway through the last scripted turn.
        box("iron", (71, 116, lo - 0.42), (69, 146, 0.6))
        box("slate", (71, 116, hi + 0.3), (69, 146, 0.6))
        for i in range(12):
            y = 49 + i * 12
            for j in range(7):
                x = 42 + j * 9.8
                box(
                    "slate" if (i + j) % 3 else "nickel",
                    (x, y, lo),
                    (9.7, 11.86, 0.2),
                    0.05,
                )
                if i in (3, 6):
                    box("ochre", (x, y, lo + 0.14), (8, 0.4, 0.05))
            box("iron", (105, y, 0), (1.7, 11.8, 27))
            box("white", (74, y, hi - 0.25), (51, 0.8, 0.3))
            box("amber", (100, y, lo + 0.25), (1, 5, 0.3))
        for x in range(40, 105, 7):
            box("nickel", (x, 186, 0), (6.78, 1, 27))
            box("iron", (x, 185, 0), (1, 2, 27))
            box("white", (x, 184, 7), (4, 0.35, 0.6))
    palette = dict(
        iron=(0.065, 0.084, 0.11),
        slate=(0.12, 0.16, 0.21),
        nickel=(0.21, 0.25, 0.29),
        ink=(0.011, 0.016, 0.022),
        ochre=(0.97, 0.42, 0.034),
        ivory=(0.8, 0.86, 0.87),
        amber=(1, 0.36, 0.055),
        white=(0.66, 0.85, 1),
    )
    mats = {}
    for finish, color in palette.items():
        mat = mats[finish] = bpy.data.materials.new(finish)
        mat.use_nodes = True
        shader = mat.node_tree.nodes["Principled BSDF"].inputs
        shader["Base Color"].default_value = (*color, 1)
        shader["Metallic"].default_value = 0.54
        shader["Roughness"].default_value = 0.34
        if finish in ("amber", "white"):
            shader["Emission"].default_value = (*color, 1)
            shader["Emission Strength"].default_value = 10 if finish == "amber" else 5
    for (_, finish, bevel), body in k.bodies.items():
        mesh = bpy.data.meshes.new(finish)
        mesh.from_pydata(body.points, [], body.faces)
        mesh.materials.append(mats[finish])
        obj = stage.item(finish, mesh, scene.collection)
        if bevel:
            obj.modifiers.new("Chamfer", "BEVEL").width = bevel


def render(key, mode, start=1):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use the isolated host command")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    width, samples = {
        "draft": (480, 3),
        "reference": (960, 6),
        "plates": (2880, 64),
        "movie": (1440, 16),
    }[mode]
    stage.settings(scene, width, samples, "OPTIX")
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_auto_tile = False
    scene.cycles.max_bounces = 3
    scene.cycles.transparent_max_bounces = 32
    scene.render.use_persistent_data = True
    scene.view_settings.exposure = -0.35
    scene.camera.data.clip_end = 12000
    scene.camera.data.clip_start = 0.05
    scene.camera.data.shift_y = 0
    name, study, player, beat, *_ = SHOTS[key]
    code = name[2]
    ref = mode == "reference"
    with probe.retail() as entries:
        script, parts, socket, basis = decode(entries, key)
        ship = (
            v.reference_model(entries, MODELS[player] + ".PAK")
            if ref
            else v.load(player)
        )
        base = v.reference_mesh(probe.triangles(parts)) if ref else v.load(study)
    ship.rotation_mode = base.rotation_mode = "XYZ"
    base.rotation_euler = (v.AXES @ Matrix(basis.T) @ v.AXES.transposed()).to_euler()
    if not ref:
        base.scale = (dict(N=1 / 0.006, F=160, M=160).get(code, 1),) * 3
    base.location = -v.xyz(basis.T @ socket)
    v.p.sky(scene, stars=1.6, fill=(0.055, 0.075, 0.12))
    v.p.key(scene, (-0.7, -0.55, 0.28), (1, 0.84, 0.65), 6)
    v.p.key(scene, (0.45, 0.4, 0.85), (0.4, 0.57, 1), 2)
    if not ref:
        if code == "E":
            # Open the GLB's continuous starboard wall into the parking apron.
            import bmesh

            for obj in base.children_recursive:
                if obj.type != "MESH":
                    continue
                bm = bmesh.new()
                bm.from_mesh(obj.data)
                faces = []
                for face in bm.faces:
                    x, y, z = face.calc_center_median() + base.location
                    if 34 < x < 56 and abs(z) < 21 and 42 < y < 425:
                        faces.append(face)
                bmesh.ops.delete(bm, geom=faces, context="FACES")
                bm.to_mesh(obj.data)
                bm.free()

        runway(scene, code)
    else:
        for y in range(0, 301, 50):
            v.p.spot(scene, (0, y, 12), (0, y, -9), (0.65, 0.8, 1), 6000, 15)
    if code == "E":
        v.p.spot(scene, (69, 105, 11), (65, 126, -12), (0.62, 0.78, 1), 15000, 18)
        v.p.spot(scene, (85, 146, 9), (67, 136, -8), (1, 0.65, 0.36), 7500, 11)
    jets = []
    if not ref and player == "kite":
        jets = [
            v.p.jet(ship, (x, 6.75, 0.02), 1, 0.38, *v.p.AMBER, 32)
            for x in (-0.375, 0.375)
        ]

    def update(t):
        pos, angles, thrust, eye, target, lens = pose(key, script, t)
        v.fly(ship, pos, angles, jets, 255 if thrust < 0 else thrust)
        v.look(scene, eye, target, lens)

    if mode == "movie":
        scene.render.fps = FPS
        scene.frame_start = start
        scene.frame_end = round(duration(script) * FPS)
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "HIGH"
        scene.render.use_file_extension = False
        suffix = "picture" if start == 1 else f"from_{start}"
        scene.render.filepath = str(OUT / f"{key}_{suffix}.mp4")

        def move(s):
            update((s.frame_current - 1) / FPS)

        bpy.app.handlers.frame_change_pre.append(move)
        bpy.ops.render.render(animation=True)
    else:
        for i, t in enumerate(
            [beat, 0, duration(script) * 0.45, duration(script) - 0.2]
            if mode == "draft"
            else [beat]
        ):
            update(t)
            scene.render.filepath = str(OUT / f"{key}_{mode}_{i}.png")
            bpy.ops.render.render(write_still=True)


def main(key, mode, start=1):
    from tools.probe import blender_path

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / f"{key}_{mode}.log").open("w") as log:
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
                key,
                mode,
                "--start",
                str(start),
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    if mode == "movie" and start > 1:
        picture = OUT / f"{key}_picture.mp4"
        tail = OUT / f"{key}_from_{start}.mp4"
        joined = OUT / f"{key}_joined.mp4"
        listing = OUT / f"{key}_parts.txt"
        listing.write_text(
            f"file '{picture.name}'\nfile '{tail.name}'\n", encoding="ascii"
        )
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "concat",
                "-i",
                str(listing),
                "-c",
                "copy",
                str(joined),
            ],
            check=True,
        )
        if frame_count(picture) != start - 1 or frame_count(
            joined
        ) != start - 1 + frame_count(tail):
            raise ValueError("Resume would skip or duplicate frames")
        joined.replace(picture)
    if mode == "plates":
        from PIL import Image

        PACK.mkdir(parents=True, exist_ok=True)
        with Image.open(OUT / f"{key}_plates_0.png") as im:
            Image.frombytes("RGB", im.size, im.convert("RGB").tobytes()).save(
                PACK / f"{key}.png"
            )


def sheet():
    from PIL import Image, ImageDraw, ImageFont

    canvas = Image.new("RGB", (1968, 44 + 754 * len(SHOTS)), "#0b111c")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("arial.ttf", 24)
    for j, title in enumerate(
        ("Decoded retail .SEN camera / OCF geometry", "4K remaster / Cycles OptiX")
    ):
        x = 16 + 976 * j
        draw.text((x, 8), title, font=font, fill="#ecf6ff")
        for i, (key, (name, _, _, beat, *_)) in enumerate(SHOTS.items()):
            y = 44 + 754 * i
            path = PACK / f"{key}.png" if j else OUT / f"{key}_reference_0.png"
            with Image.open(path) as im:
                canvas.paste(im.resize((960, 720), Image.Resampling.LANCZOS), (x, y))
            label = key.replace("_", " ").title().replace("Galspan", "GalSpan")
            draw.text(
                (x, y + 722),
                f"{name}    /    {label}    /    T + {beat:.2f} s",
                font=font,
                fill="#8addec",
            )
    canvas.save(OUT / "starbase_cutscenes_compare.png")


def frame_count(path):
    return int(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_frames",
                "-of",
                "csv=p=0",
                str(path),
            ]
        )
    )


def mux(keys, path):
    """Decode ADPCM once at native rate. Preserve every sample in ALAC.
    Pad the shorter track per segment before joining to keep cue onsets exact.
    """
    import math
    import tempfile

    ff = ["ffmpeg", "-v", "error", "-y"]
    sources = []
    filters = []
    inputs = []
    with tempfile.TemporaryDirectory(dir=OUT) as temp, probe.retail() as entries:
        for i, key in enumerate(keys):
            script = decode(entries, key)[0]
            cue, delay = dict(script["DIALOG"])["PLAY"]
            wav = entries[cue.upper()]
            if delay or wav.fields(22, "HI") != (2, 22050):
                raise ValueError(cue)
            pcm = subprocess.run(
                [*ff, "-i", "pipe:0", "-f", "s16le", "pipe:1"],
                input=wav.read(0, wav.size),
                capture_output=True,
                check=True,
            ).stdout
            raw = Path(temp) / f"{key}.pcm"
            raw.write_bytes(pcm)
            picture = OUT / f"{key}_picture.mp4"
            count = round(duration(script) * FPS)
            if frame_count(picture) != count:
                raise ValueError(f"Incomplete render for {key}")
            frames = max(count, math.ceil(len(pcm) / 4 / 735))
            sources.extend(
                [
                    "-i",
                    str(picture),
                    "-f",
                    "s16le",
                    "-ar",
                    "22050",
                    "-ac",
                    "2",
                    "-i",
                    str(raw),
                ]
            )
            filters.extend(
                [
                    f"[{2 * i}:v]tpad=stop_mode=clone:stop={frames - count}[v{i}]",
                    f"[{2 * i + 1}:a]apad=whole_len={frames * 735}[a{i}]",
                ]
            )
            inputs.append(f"[v{i}][a{i}]")
        filters.append("".join(inputs) + f"concat=n={len(keys)}:v=1:a=1[v][a]")
        subprocess.run(
            [
                *ff,
                *sources,
                "-filter_complex",
                ";".join(filters),
                "-map",
                "[v]",
                "-map",
                "[a]",
                "-c:v",
                "libx264",
                "-crf",
                "15",
                "-preset",
                "fast",
                "-pix_fmt",
                "yuv420p",
                "-r",
                str(FPS),
                "-c:a",
                "alac",
                "-movflags",
                "+faststart",
                str(path),
            ],
            check=True,
        )


def export(key):
    if key in MONTAGE:
        mux(MONTAGE, OUT / "starbase_arrivals_reel.mp4")
    else:
        mux([key], OUT / (key.split("_")[0] + "_departure_remaster.mp4"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--start",
        type=int,
        default=1,
        help="Resume a finalized partial movie at this frame",
    )
    parser.add_argument("key", choices=["all", *SHOTS])
    parser.add_argument(
        "mode", choices=["draft", "reference", "plates", "movie", "sheet", "mux"]
    )
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if v.p.bpy else None)
    if args.mode == "sheet":
        sheet()
    else:
        keys = list(SHOTS) if args.key == "all" else [args.key]
        if args.mode != "mux":
            for key in keys:
                (render if v.p.bpy else main)(key, args.mode, args.start)
        if not v.p.bpy and args.mode in ("movie", "mux"):
            for key in keys:
                if key not in MONTAGE:
                    export(key)
            if args.key == "all" or (args.mode == "mux" and args.key in MONTAGE):
                export(MONTAGE[0])

"""Private scene studies. Run with python -m tools.studio.cinematics_v2 sol|tcg draft|plates|movie|reference|sheet.

Positions use tenths of a model unit, converted from SEN right/up/forward to
Blender right/up/-Y. Interpolation, focal lengths and the gate approach are
staging assumptions. TARGET tracks the player directly without engine damping.
"""

import argparse
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.studio import cinematics_pilot as p, ocf_probe as probe  # noqa: E402

OUT = ROOT / ".local/cinematics-v2"
STUDIES = ROOT / "assets/studies"
NAMES = {"sol": "sol_departure", "tcg": "tcg_travel"}
BEATS = {"sol": (1.5, 5.4, 11.98, 13.3), "tcg": (2, 6, 13.75, 16.5)}
PREFIX = {"sol": "departure", "tcg": "tcg_gate"}
FPS = 30
TRANSIT = 8.0
CUT = 14.0
FRAMES = {"sol": 459, "tcg": 540}

if p.bpy:
    import bpy
    from mathutils import Matrix, Vector
    from tools.studio import stage, tcg_gates_faithful as gate

    AXES = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))


def rows(cfg, prefix):
    return [dict(cfg[k]) for k in sorted(cfg) if k.startswith(prefix)]


def decode(entries):
    sol, hyper, gate_cfg, way, flare = [
        probe.config(entries[name])
        for name in ("SBEA01LE.SEN", "HYPER1.SEN", "STARGATE.ANM", "GATE_WAY.ANM", "GATE_FLR.ANM")
    ]
    (dock,) = (part for part in probe.assemble(entries, "SBASE_E.OCF").values() if "DOCK" in part["fields"])
    socket = dock["fields"]["DOCK"][0]
    return dict(
        sol=sol,
        hyper=hyper,
        origin=dock["sockets"][socket],
        basis=dock["matrix"],
        gate=rows(gate_cfg, "GATE_OPEN_CAMERA_FRAME_"),
        joints=[gate_cfg[k] for k in sorted(gate_cfg) if k.startswith("GATE_OPEN_FRAME_")],
        way=rows(way, "GATEWAY_OPEN_FRAME_"),
        flare=rows(flare, "GATEWAY_OPEN_FRAME_"),
    )


def track(frames, time, field, initial, angles=False):
    """Sample absolute time. A CUT replaces the previous destination immediately.

    Missing fields hold their last value. Each pause follows the move and a
    zero-length move applies at its start, including the ignition at six seconds.
    """
    start = np.asarray(initial, float)
    for frame in frames:
        duration = frame.get("TIME", [0])[0]
        begin = np.asarray(frame.get("CUT", start), float)
        end = np.asarray(frame.get(field, begin), float)
        if time < duration:
            delta = end - begin
            if angles:
                delta = (delta + 180) % 360 - 180
            return begin + delta * max(0, time) / duration
        time -= duration + frame.get("PAUSE", [0])[0]
        if time < 0:
            return end
        start = end
    return start


def ship_pose(script, time):
    init = dict(script["INIT"])
    frames = rows(script, "FRAME_")
    return (
        track(frames, time, "PLAYER_MOVETO", init["PLAYER_POS"]) / 10,
        track(frames, time, "PLAYER_ROTATE", init["PLAYER_ANGLE"], True),
        track(frames, time, "PLAYER_THRUST", [50])[0],
    )


def gate_pose(data, time):
    # A/C/E match. B/D/F have the opposite sign from the reflected mounting.
    def angle(part):
        frames = []
        for group in data["joints"]:
            frame = dict(group)
            for key, value in group:
                if key == "PART_DEST" and value[0] == part + "_A":
                    frame["angle"] = value[1:2]
            frames.append(frame)
        return track(frames, time, "angle", [0])[0]

    return (
        *(angle(part) for part in ("HINGE", "PYLON", "TIP")),
        *(track(data[k], time, "SCALE", [0])[0] for k in ("way", "flare")),
    )


def orbit(pose):
    radius, yaw, pitch = pose
    a, b = map(math.radians, (yaw, pitch))
    return radius / 10 * np.array([math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)])


def xyz(point):
    x, y, z = point
    return Vector((x, -z, y))


def load(key):
    bpy.ops.import_scene.gltf(filepath=str(STUDIES / key / "r01/near.glb"))
    return bpy.data.objects[key]


def look(scene, eye, target, lens):
    camera = scene.camera
    camera.location = xyz(eye)
    camera.rotation_euler = (xyz(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = lens


def fly(ship, pos, angles, jets, thrust):
    ship.location = xyz(pos)
    ship.rotation_euler = (AXES @ Matrix(probe.rotation(angles)) @ AXES.transposed()).to_euler()
    for jet in jets:
        jet.scale.z = 0.5 + thrust / 32
        jet.location.y = 6.75 + jet.scale.z / 2


def departure(scene, data, ship, jets, reference):
    base = reference_mesh(probe.triangles(reference)) if reference else load("sol_starbase")
    base.location = -xyz(data["origin"])
    p.sky(scene, stars=1.4, fill=(0.045, 0.055, 0.085))
    p.body(scene, (0.85, 0.68), 0.68, 4200, "Jupiter", (-0.7, -0.55, 0.28), power=0.7).location = (
        4200,
        -2200,
        1200,
    )
    p.body(scene, (0.27, 0.37), 0.13, 3200, "Europa", (-0.7, -0.55, 0.28)).location = (3200, 430, -470)
    p.key(scene, (-0.7, -0.55, 0.28), (1, 0.88, 0.72), 6)
    p.key(scene, (0.45, 0.4, 0.85), (0.4, 0.57, 1), 1.8)
    for i in range(10):
        y = 21 + 28 * i
        p.spot(scene, (-12, y, 12), (2, y, -8), (0.58, 0.8, 1), 14500, 14)
        p.spot(scene, (11, y, 12), (25, y, -6), (0.78, 0.9, 1), 13000, 12)
        for side in (-1, 1):
            p.spot(scene, (29 * side, y, -8), (12 * side, y, -5), (1, 0.52, 0.21), 2800, 8)

    # Follow the nozzles through the scripted yaw and pitch changes.
    wash = bpy.data.lights.new("Exhaust bounce", "POINT")
    wash.color = (1, 0.29, 0.055)
    wash.shadow_soft_size = 2
    glow = stage.item("Exhaust bounce", wash, scene.collection)
    glow.parent = ship

    def update(t):
        pos, angles, thrust = ship_pose(data["sol"], t)
        fly(ship, pos, angles, jets, thrust)
        glow.location = (0, 7.5 + thrust / 65, -1.1)
        wash.energy = 3600 + 32 * thrust
        cam = track(rows(data["sol"], "CAMERA_FRAME_"), t, "MOVETO", np.zeros(6))
        look(scene, cam[:3] / 10, pos, 26 if t < 4 else 20 if t < 8 else 53 - 9 * (t - 8) if t < 12 else 37)

    return update


def render(key, mode):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Run the host command to start an isolated Blender session")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    movie = mode == "movie"
    width, samples = {"draft": (480, 3), "reference": (960, 6), "plates": (2880, 64), "movie": (1440, 16)}[
        mode
    ]
    stage.settings(scene, width, samples, "OPTIX")
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_auto_tile = False
    scene.cycles.transparent_max_bounces = 32
    scene.cycles.max_bounces = 3
    scene.render.use_persistent_data = movie
    scene.view_settings.exposure = -0.35
    scene.camera.location = (0, 0, 0)
    scene.camera.data.clip_end = 10000
    scene.camera.data.clip_start = 0.05
    scene.camera.data.shift_y = 0
    scene.camera.data.lens = 35
    with probe.retail() as entries:
        data = decode(entries)
        ref = mode == "reference"
        ship = reference_model(entries, "ORION.PAK") if ref else load("kite")
        jets = [] if ref else [p.jet(ship, (x, 6.75, 0.02), 1, 0.38, *p.AMBER, 32) for x in (-0.375, 0.375)]
        if key == "sol":
            update = departure(
                scene, data, ship, jets, probe.assemble(entries, "SBASE_E.OCF") if ref else None
            )
        else:
            update = travel(scene, data, ship, jets, entries if ref else None)
        if movie:
            scene.render.fps = FPS
            scene.frame_start = 1
            scene.frame_end = FRAMES[key]
            scene.render.image_settings.file_format = "FFMPEG"
            scene.render.ffmpeg.format = "MPEG4"
            scene.render.ffmpeg.codec = "H264"
            scene.render.ffmpeg.constant_rate_factor = "HIGH"
            scene.render.use_file_extension = False
            scene.render.filepath = str(OUT / (key + "_picture.mp4"))

            def pose(s):
                update((s.frame_current - 1) / FPS)

            bpy.app.handlers.frame_change_pre.append(pose)
            bpy.ops.render.render(animation=True)
        else:
            for i, t in enumerate(BEATS[key], 1):
                update(t)
                scene.render.filepath = str(OUT / f"{key}_{mode}_{i}.png")
                bpy.ops.render.render(write_still=True)


def main(key, mode):
    from tools.probe import blender_path

    OUT.mkdir(parents=True, exist_ok=True)
    if mode == "sheet":
        return sheet(key)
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
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    if mode == "movie":
        mux(key)
    if mode == "plates":
        from PIL import Image

        for i in range(1, 5):
            with Image.open(OUT / f"{key}_plates_{i}.png") as im:
                clean = Image.frombytes("RGB", im.size, im.convert("RGB").tobytes())
                clean.save(p.PACK / f"{PREFIX[key]}_{i}.png")


def mux(key):
    # Blender 3.3's sound mixer only offers fixed mix rates. Copy the built-in
    # H.264 stream and feed the original WAV directly to AAC at its native rate.
    with probe.retail() as entries:
        wav = entries["EURPLNCH.WAV" if key == "sol" else "HYPERSEQ.WAV"]
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(OUT / (key + "_picture.mp4")),
                "-i",
                "pipe:0",
                # Keep AAC priming at the start of the timeline. Delay in
                # native samples so MP4 edit-list rounding cannot shift cues.
                *(["-af", f"adelay={round(TRANSIT * 22050)}S:all=1"] if key == "tcg" else []),
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-movflags",
                "+faststart",
                str(OUT / (NAMES[key] + "_remaster.mp4")),
            ],
            input=wav.read(0, wav.size),
            check=True,
        )


def reference_mesh(tris):
    """Untextured geometry check, kept in memory for private renders only."""
    mesh = bpy.data.meshes.new("Decoded surface")
    mesh.from_pydata(
        [xyz(v) for v in tris.reshape((-1, 3))], [], np.arange(tris.size // 3).reshape((-1, 3)).tolist()
    )
    return stage.item("Decoded surface", mesh, bpy.context.scene.collection)


def reference_model(entries, name):
    meshes = probe.model(entries[name], {})[0]
    return reference_mesh(np.concatenate([m[0][m[2][probe.visible(m)]] for m in meshes]))


def sheet(key):
    from PIL import Image, ImageDraw, ImageFont

    canvas = Image.new("RGB", (1968, 3060), "#0b111c")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("arial.ttf", 24)
    for j, title in enumerate(("Decoded geometry  /  script camera", "Remaster  /  Cycles")):
        draw.text((16 + 976 * j, 9), title, fill="#e0ebfa", font=font)
        for i, t in enumerate(BEATS[key], 1):
            path = p.PACK / f"{PREFIX[key]}_{i}.png" if j else OUT / f"{key}_reference_{i}.png"
            y = 44 + (i - 1) * 751
            with Image.open(path) as im:
                canvas.paste(im.resize((960, 720), Image.Resampling.LANCZOS), (16 + 976 * j, y))
            draw.text((16 + 976 * j, y + 721), f"{i:02d}    T + {t:.2f} s", fill="#8addec", font=font)
    canvas.save(OUT / (NAMES[key] + "_compare.png"))


def mechanism(scene):
    # The production GLB batches meshes by material. Its source retains the
    # group names and pivots needed to animate the same near geometry.
    with bpy.data.libraries.load(str(STUDIES / "relay/r01/source.blend")) as (src, dest):
        dest.collections = ["near"]
    collection = dest.collections[0]
    scene.collection.children.link(collection)
    joints = []
    for obj in collection.objects:
        rack, group = obj.name.split(" | ")[0].split()
        obj.animation_data_clear()
        obj.parent = None
        if group in ("Knuckle", "Carriage", "Blade"):
            mount = gate.mounting("relay", int(rack[0]) - 1, 1 if rack[1] == "A" else -1)
            basis = np.array(AXES.to_4x4()) @ mount
            joints.append((obj, group, basis, np.linalg.inv(basis)))

    def move(a, b, c):
        hinge = gate.swing((-29.2, 0, 5.9), a)
        transforms = {
            "Knuckle": hinge,
            "Carriage": hinge @ gate.swing((-21, 0, -16.3), b),
            "Blade": hinge @ gate.swing((-19.5, 0, -22.6), c),
        }
        for obj, group, basis, inverse in joints:
            obj.matrix_basis = Matrix(basis @ transforms[group] @ inverse)

    return collection, move


def tunnel():
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=18.72, depth=1000, end_fill_type="NOTHING")
    tube = bpy.context.object
    tube.rotation_euler.x = math.pi / 2
    tube.visible_shadow = False
    mat = bpy.data.materials.new("Indigo transit")
    tube.data.materials.append(mat)
    g = p.Shader(mat)
    axes = g.node("SeparateXYZ")
    g.wire(axes.inputs[0], g.node("TexCoord").outputs["Object"])
    a = g.op("ARCTAN2", axes.outputs["Y"], axes.outputs["X"])
    z = axes.outputs["Z"]
    phase = g.op("SINE", g.op("MULTIPLY", z, 0.056), 0)
    turn = g.op("ADD", a, g.op("MULTIPLY", phase, 0.23))
    cloud = g.noise(p.around(g, turn, 1.3, g.op("MULTIPLY", z, 0.009)), 1.25, 6, 0.6, 0.65)
    filaments = g.ramp(
        cloud,
        [
            (0.29, (0.003, 0.002, 0.024)),
            (0.46, (0.045, 0.018, 0.24)),
            (0.49, (0.06, 0.12, 0.61)),
            (0.5, (0.35, 0.72, 1.9)),
            (0.51, (0.06, 0.1, 0.5)),
            (0.54, (0.02, 0.012, 0.14)),
            (0.7, (0.002, 0.002, 0.023)),
        ],
    )
    cells = g.node("TexVoronoi")
    g.wire(cells.inputs["Vector"], p.around(g, a, 3, g.op("MULTIPLY", z, 0.004)))
    rays = g.ramp(cells.outputs["Distance"], [(0, (2, 3, 5)), (0.14, (0.1, 0.34, 1)), (0.22, (0, 0, 0))])
    fade = g.ramp(g.op("DIVIDE", z, 500), [(0.52, (1, 1, 1)), (0.99, (0, 0, 0))])
    p.additive(g, g.blend("MULTIPLY", g.blend("ADD", filaments, rays), fade), 0.95)
    return tube


def travel(scene, data, ship, jets, entries):
    p.sky(scene, stars=1.6, fill=(0.06, 0.08, 0.14))
    p.gate_light(scene, 5)
    p.key(scene, (-0.3, 0.8, 0.45), (0.55, 0.78, 1), 4)
    if entries:
        closed, opened = [reference_mesh(gate.reference(entries, "relay", state)) for state in (False, True)]
        tube = reference_model(entries, "WRPTUBE.PAK")
        tube.visible_shadow = False
        # Keep the opaque tube from blocking the inspection lights.
        clay = bpy.data.materials.new("Tube inspection")
        clay.use_nodes = True
        clay.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.08, 0.13, 0.22, 1)
        tube.data.materials.append(clay)
    else:
        collection, move = mechanism(scene)
        tube = tunnel()
        mouth = p.billboard(
            [(Vector((0, -490, 0)), 110, 110)], p.sprite("Arrival", (0.29, 0.56, 1), 5, 0.22, 4)
        )
        field = p.vortex(None, 1, 1.65, 0.32, depth=-18.8)
        p.flare(Vector((0, 8, 0)), 18, 10)
        flash = bpy.data.objects["Ignition flare"]
        light = bpy.data.objects["Ignition light"]
        emitters = [
            xyz((gate.mounting("relay", i, side) @ (-3.88, j * 3.8, 6.89, 1))[:3])
            for i in range(3)
            for side in (-1, 1)
            for j in (-1, 0, 1)
        ]
        rng = np.random.default_rng(41)
        particles = []
        for j, color in enumerate(((0.1, 0.37, 1), (0.43, 0.12, 1))):
            seeds = np.repeat(emitters, 16, axis=0)
            n = len(seeds)
            obj = p.billboard([(Vector(), 1, 1)] * n, p.sprite("Mote", color, 5))
            particles.append((obj, seeds, rng.random((n, 1)), rng.normal(size=(n, 3))))

    def update(t):
        inside = t >= CUT
        tube.hide_render = not inside
        if entries:
            closed.hide_render = t > 6
            opened.hide_render = t <= 6 or inside
        else:
            collection.hide_render = inside
            mouth.hide_render = not inside
            a, b, c, scale, flare = gate_pose(data, t)
            move(a, b, c)
            field.hide_render = inside or not flare
            field.scale = (scale,) * 3
            field.rotation_euler.y = -0.65 * t
            flash.hide_render = light.hide_render = inside or not flare
            flash.scale = (flare,) * 3
            light.data.energy = 1400 * flare**2
        if inside:
            elapsed = t - TRANSIT
            pos, angles, _ = ship_pose(data["hyper"], elapsed)
            init = dict(data["hyper"]["INIT"])["CAMERA"]
            camera = track(rows(data["hyper"], "CAMERA_FRAME_"), elapsed, "MOVETO_R", init)
            look(scene, pos + orbit(camera), pos, 44)
            fly(ship, pos, angles, jets, 245)
            return
        camera = track(data["gate"], t, "CAMERA_DEST", data["gate"][0]["CAMERA_DEST"])
        look(scene, orbit(camera), np.zeros(3), 12 + 29 * p.between(t, 5, 11))
        # The gate animation contains no player track. Join the two scripts
        # with a staged axial approach, reaching the origin at the tube cut.
        distance = 56 - 24 * (t / CUT) - 32 * p.between(t, 12, CUT) ** 2
        fly(ship, (0, 0, -distance), (0, 0, 0), jets, 80 + 165 * p.between(t, 12, CUT))
        if not entries:
            rot = scene.camera.rotation_euler
            flash.rotation_euler = (rot.to_matrix() @ Matrix.Rotation(-math.pi / 2, 3, "X")).to_euler()
            corners = np.array([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]) @ np.array(rot.to_matrix()).T
            for j, (obj, sources, phase, noise) in enumerate(particles):
                obj.hide_render = t < j or t > 6.6
                if obj.hide_render:
                    continue
                u = (phase + t * 0.85 + t * t * 0.08) % 1
                centers = sources * (1 - u) + noise * u * (1 - u) * 3
                size = (0.08 + 0.35 * min(1, t / 6)) * (1 - p.between(t, 6, 6.6))
                verts = centers[:, None, :] + corners[None, :, :] * size
                obj.data.vertices.foreach_set("co", verts.astype("f").ravel())
                obj.data.update()

    return update


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", choices=NAMES)
    parser.add_argument("mode", choices=("draft", "plates", "movie", "reference", "sheet"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if p.bpy else None)
    (render if p.bpy else main)(args.key, args.mode)

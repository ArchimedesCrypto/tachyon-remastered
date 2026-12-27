"""Regional excerpts. Run python -m tools.studio.cinematics_regions draft|reference|plates|movie|sheet [key].

SEN clocks are offline estimates. Rebase each excerpt to its midpoint and
normalize distances for the study models. Blocking, lens and AI flight are
art direction. No SBF playback rate or excerpt sync is established.
"""

import argparse
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.studio import cinematics_v2 as v  # noqa: E402

p, probe, OUT = v.p, v.probe, v.OUT
PACK = v.STUDIES / "cinematics_regions/r01"
# SEN, hero second, station and foreground studies with private geometry counterparts
REGIONS = {
    "sol": ("SOL_INT1", 3.4, ("sol_starbase", "SBASE_E.OCF"), ("kite", "ORION.PAK")),
    "hub": ("NEU_INT1", 15, ("alpha_starbase", "SBASE_N.OCF"), ("sable", "WASP.PAK")),
    "bora": (
        "BOR_INT1",
        16,
        ("bora_station", "SBASE_B.OCF"),
        ("cutlass", "CUTLESS.PAK"),
    ),
    "galspan": (
        "GAL_INT1",
        10.5,
        ("galspan_station", "SBASE_G.OCF"),
        ("pegasus", "PEGASUS.PAK"),
    ),
    "frontier": (
        "FRO_INT1",
        7,
        ("frontier_starbase", "SBASE_F.OCF"),
        ("atlantic_casino", "ATLCITY.OCF"),
    ),
    "mystery": (
        "MYS_INT1",
        5,
        ("mystery_starbase", "SBASE_M.OCF"),
        ("singularity_array", "CASARRAY.OCF"),
    ),
}
KEYS = (*REGIONS, "exile")
BEATS = {key: {key + "_intro": spec[1]} for key, spec in REGIONS.items()}
BEATS["exile"] = {"exile_megagate_1": 4, "exile_megagate_2": 12}
if p.bpy:
    import bpy
    from mathutils import Matrix, Vector
    from tools.studio import stage, tcg_gates_faithful as gate


def decode(entries):
    names = [r[0] for r in REGIONS.values()] + ["EARTH01", "EARTH05", "EARTH06A"]
    scripts = {name: probe.config(entries[name + ".SEN"]) for name in names}
    scripts["gate"] = probe.config(entries["MEGAGATE.ANM"])
    return scripts


def camera(script, t):
    """Sample Cartesian shots with three- or six-component cuts and destinations."""
    frames = v.rows(script, "CAMERA_FRAME_")
    pos, rot = [], []
    for f in frames:
        a = {k: f[k] for k in ("TIME", "PAUSE") if k in f}
        b = a.copy()
        for k in ("CUT", "MOVETO"):
            if k in f:
                a[k] = f[k][:3]
                if len(f[k]) == 6:
                    b[k] = f[k][3:]
        if "AIM" in f:
            b["MOVETO"] = f["AIM"]
        pos.append(a)
        rot.append(b)
    init = dict(script["INIT"]).get("CAMERA", [0] * 6)
    return v.track(pos, t, "MOVETO", init[:3]), v.track(
        rot, t, "MOVETO", init[3:], True
    )


def actor(script, t, name="PLAYER"):
    """Sample explicit world tracks. Missing channels (including RUN_AI) have no known pose."""

    def sample(offset, suffix):
        field = name + suffix
        frames = []
        elapsed = 0
        known = False
        for row in v.rows(script, "FRAME_"):
            forced = row.get(name + "_FORCETO", [])[offset : offset + 3]
            frame = row.copy()
            if forced:
                frame["CUT"] = forced
                known |= elapsed <= t
            frames.append(frame)
            elapsed += row.get("TIME", [0])[0] + row.get("PAUSE", [0])[0]
        if known:
            return v.track(frames, t, field, np.zeros(3), bool(offset))
        return None

    return sample(0, "_MOVETO_W"), sample(3, "_ROTATE_W")


def vortex_scale(t):
    return 0 if t < 6 else 0.1 + 1.9 * min((t - 6) / 6, 1)


def joints(anim, t):
    frames = []
    for name in sorted(anim):
        if name.startswith("GATE_OPEN_FRAME_"):
            row = dict(anim[name])
            for k, x in anim[name]:
                if k == "PART_DEST":
                    row[x[0]] = x[1:]
            frames.append(row)
    return [
        v.track(frames, t, k + "_A", [0] * 3)[i]
        for k, i in (
            ("HINGE", 1),
            ("BIGARM", 2),
            ("MIDARM", 2),
            ("ENDARM", 2),
            ("TIP", 0),
        )
    ]


def mechanism():
    # The near GLB batches by material. Use its unbatched near source for the six articulated racks.
    with bpy.data.libraries.load(str(v.STUDIES / "mega_gate/r01/source.blend")) as (
        src,
        dest,
    ):
        dest.collections = ["near"]
    collection = dest.collections[0]
    bpy.context.scene.collection.children.link(collection)
    parts = []
    for obj in collection.objects:
        rack, group = obj.name.split(" | ")[0].split()
        obj.animation_data_clear()
        obj.parent = None
        if group in gate.mechanisms("mega_gate"):
            basis = np.array(v.AXES.to_4x4()) @ gate.mounting(
                "mega_gate", int(rack[0]) - 1, 1 if rack[1] == "A" else -1
            )
            parts.append((obj, group, basis, np.linalg.inv(basis)))

    def move(h, a, b, c, tip):
        shoulder = gate.swing((-26, -3.7, 0), roll=a)
        tilt = np.eye(4)
        tilt[:3, :3] = probe.rotation((0, h, 0))
        pivot = np.array([-26, -3.7, 0])
        tilt[:3, 3] = pivot - tilt[:3, :3] @ pivot
        shoulder = tilt @ shoulder
        elbow = shoulder @ gate.swing((-31.6, -2.5, 0), roll=b)
        tendon = elbow @ gate.swing((-26, 8.4, 0), roll=c)
        poses = dict(
            Shoulder=shoulder,
            Elbow=elbow,
            Tendon=tendon,
            Iris=tendon @ gate.swing((12.6, 5.9, -7), tip),
        )
        for obj, group, basis, inv in parts:
            obj.matrix_basis = Matrix(basis @ poses[group] @ inv)

    return move


def model(spec, ref, size):
    key, name = spec
    if ref:
        obj = (
            v.reference_mesh(probe.triangles(probe.assemble(ref, name)))
            if name.endswith(".OCF")
            else v.reference_model(ref, name)
        )
    else:
        obj = v.load(key)
    bpy.context.view_layer.update()
    corners = np.array(
        [
            tuple(o.matrix_world @ Vector(c))
            for o in (obj, *obj.children_recursive)
            if o.type == "MESH"
            for c in o.bound_box
        ]
    )
    scale = size / np.ptp(corners, axis=0).max()
    center = Vector((corners.min(0) + corners.max(0)) / 2)
    obj.rotation_mode = "XYZ"
    obj.scale = (scale,) * 3

    def place(pos, angles):
        rot = v.AXES @ Matrix(probe.rotation(angles)) @ v.AXES.transposed()
        obj.rotation_euler = rot.to_euler()
        obj.location = v.xyz(pos) - rot @ center * scale

    return place


def region(scene, key, data, ref):
    name, mid, station, craft = REGIONS[key]
    script = data[name]
    index = list(REGIONS).index(key)
    sign = 1 if index % 2 == 0 else -1
    sun = (-0.65 * sign, 0.68, 0.54)
    p.sky(scene, seed=12 + index, stars=2.25, fill=(0.105, 0.135, 0.21))
    p.key(scene, sun, (1, 0.83, 0.65), 7)
    p.key(scene, (0.55, -0.7, 0.25), (0.38, 0.58, 1), 4)
    p.body(
        scene,
        (0.5, 0.5),
        (0.72, 0.51, 0.42, 0.65, 0.32, 0.84)[index],
        2200,
        "Jupiter" if key in ("sol", "bora", "frontier") else "Europa",
        sun,
        seed=index + 4,
        power=0.65,
    ).location = (sign * 820, -2200, 490 if key != "mystery" else -650)
    base = model(station, ref, 164 if key != "frontier" else 186)
    base((-sign * 34, 6, 265), (32 * sign, -24, 6 * sign))
    if key == "bora":
        model(("bora_carrier", "BORCARRI.OCF"), ref, 68)((46, 22, 173), (-62, 10, 4))
    ship = model(craft, ref, 23 if key in ("frontier", "mystery") else 30)
    origin, angles = camera(script, mid)
    basis = probe.rotation(angles).T
    travel = np.linalg.norm(camera(script, mid + 1.5)[0] - camera(script, mid - 1.5)[0])

    def update(t):
        dt = t - mid
        point, aim = camera(script, mid + dt * 0.22 if key == "galspan" else t)
        eye = basis @ (point - origin) * 18 / max(1, travel)
        direction = basis @ probe.rotation(aim)[:, 2]
        if key == "sol" and dt < -1.5:
            # Opening two seconds of the separate EARTH01 dolly before the player cut.
            intro = data["EARTH01"]
            a, r = camera(intro, 0)
            b, _ = camera(intro, dt + 3.5)
            eye = probe.rotation(r).T @ (b - a) / 60 + [25, 15, -38]
            ship((16, -10, 65), (-115, -4.5, 10))
            v.look(scene, eye, (0, 0, 245), 39)
            return
        if key == "sol":
            pos, rot = actor(script, t)
            start, _ = actor(script, mid)
            # TARGET PLAYER. Preserve the bearing change around the stationary camera.
            axis = probe.rotation(
                [np.degrees(np.arctan2(*(start - origin)[[0, 2]])), 0, 0]
            ).T
            delta = axis @ (pos - start) / 10
            ship(np.array([16, -10, 65]) + delta, rot)
            direction = np.array([0, 0, 1]) + delta / 100
        else:
            static = key in ("frontier", "mystery")
            ship(
                (
                    sign * (14 if static else 14 - 3 * dt),
                    -8,
                    65 if static else 65 + 5 * dt,
                ),
                (-sign * 52, 15, -12 * sign),
            )
        v.look(scene, eye, eye + direction, 33)

    return update


def exile(scene, data, ref):
    p.sky(scene, stars=1.7, fill=(0.07, 0.065, 0.14))
    p.gate_light(scene, 5)
    p.key(scene, (-0.3, 0.8, 0.45), (0.55, 0.78, 1), 5)
    ship = model(("sol_shuttle_exile", "SOLSHUT.PAK"), ref, 28)
    if ref:
        states = [
            v.reference_mesh(gate.reference(ref, "mega_gate", s)) for s in (False, True)
        ]
    else:
        move = mechanism()
        field = p.vortex(None, 1, 1.8, 0.32, depth=-18.8)
    orbit = next(
        r
        for r in v.rows(data["EARTH05"], "CAMERA_FRAME_")
        if r.get("ANCHOR") == ["SOLShuttle"] and "MOVETO_R" in r
    )

    def update(t):
        if ref:
            states[0].hide_render = t >= 12
            states[1].hide_render = t < 12
        else:
            move(*joints(data["gate"], t))
            field.hide_render = not vortex_scale(t)
            field.scale = (max(0.1, vortex_scale(t)),) * 3
            field.rotation_euler.y = t * 0.42
        z = -115 + 5 * t + 95 * max(0, (t - 10) / 4) ** 2
        ship((0, 0, z), (0, 0, 0))
        cam = v.track(
            v.rows(data["gate"], "GATE_OPEN_CAMERA_FRAME_"), t, "CAMERA_DEST", [0] * 3
        )
        eye = v.orbit(cam)
        if t < 3:
            eye = np.array([0, 0, z]) - v.orbit(
                v.track([orbit], t, "MOVETO_R", orbit["CUT"])
            )
            v.look(scene, eye, (0, 0, z + 28), 50)
        elif t < 9:
            v.look(scene, eye, (0, 0, -21), 24)
        else:
            delta = camera(data["EARTH06A"], t - 9)[0] - camera(data["EARTH06A"], 0)[0]
            v.look(scene, np.array([60, 32, -216]) + delta / 14, (0, 0, -5), 29)

    return update


def render(key, mode):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use the host command")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    movie = mode == "movie"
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
    scene.cycles.transparent_max_bounces = 32
    scene.cycles.max_bounces = 3
    scene.render.use_persistent_data = movie
    if movie:
        scene.use_nodes = False
    scene.view_settings.exposure = -0.35
    scene.camera.data.clip_end = 10000
    scene.camera.data.clip_start = 0.05
    scene.camera.data.shift_y = 0
    scene.camera.data.lens = 36
    with probe.retail() as entries:
        data = decode(entries)
        ref = entries if mode == "reference" else None
        update = (
            exile(scene, data, ref) if key == "exile" else region(scene, key, data, ref)
        )
        if movie:
            scene.render.fps = 30
            scene.frame_start = 1
            scene.frame_end = 420 if key == "exile" else 150 if key == "sol" else 90
            scene.render.image_settings.file_format = "FFMPEG"
            scene.render.ffmpeg.format = "MPEG4"
            scene.render.ffmpeg.codec = "H264"
            scene.render.ffmpeg.constant_rate_factor = "HIGH"
            scene.render.use_file_extension = False
            scene.render.filepath = str(
                OUT
                / (
                    "exile_megagate_remaster.mp4"
                    if key == "exile"
                    else key + "_region.mp4"
                )
            )

            def pose(s):
                update(
                    (s.frame_current - 1) / 30
                    + (
                        0
                        if key == "exile"
                        else REGIONS[key][1] - (3.5 if key == "sol" else 1.5)
                    )
                )

            bpy.app.handlers.frame_change_pre.append(pose)
            bpy.ops.render.render(animation=True)
        else:
            for name, t in BEATS[key].items():
                update(t)
                scene.render.filepath = str(OUT / f"{name}_{mode}.png")
                bpy.ops.render.render(write_still=True)


def main(key, mode):
    from tools.probe import blender_path
    from PIL import Image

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
                mode,
                key,
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    if mode == "plates":
        PACK.mkdir(parents=True, exist_ok=True)
        for name in BEATS[key]:
            with Image.open(OUT / f"{name}_plates.png") as im:
                Image.frombytes("RGB", im.size, im.convert("RGB").tobytes()).save(
                    PACK / f"{name}.png"
                )


def reel():
    listing = OUT / "regions.txt"
    listing.write_text("".join(f"file '{key}_region.mp4'\n" for key in REGIONS))
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-i",
            str(listing),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(OUT / "regional_intros_reel.mp4"),
        ],
        check=True,
    )


def sheet():
    from PIL import Image, ImageDraw, ImageFont

    canvas = Image.new("RGB", (1968, 6060), "#0b111c")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("arial.ttf", 23)
    for j, title in enumerate(
        ("Decoded retail .SEN camera / staged geometry", "4K remaster / Cycles")
    ):
        x = 16 + j * 976
        draw.text((x, 8), title, font=font, fill="white")
        y = 44
        for key in ("sol", "exile", *KEYS[1:-1]):
            for name, t in BEATS[key].items():
                with Image.open(
                    PACK / f"{name}.png" if j else OUT / f"{name}_reference.png"
                ) as im:
                    canvas.paste(
                        im.resize((960, 720), Image.Resampling.LANCZOS), (x, y)
                    )
                draw.text(
                    (x, y + 720),
                    f"{name.replace('_', ' ').title()}    /    {t:.2f} s",
                    font=font,
                    fill="#8addec",
                )
                y += 751
    canvas.save(OUT / "regional_exile_compare.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=("draft", "reference", "plates", "movie", "sheet", "reel")
    )
    parser.add_argument("keys", nargs="*")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if p.bpy else None)
    if args.mode == "sheet":
        sheet()
    elif args.mode == "reel":
        reel()
    else:
        for key in args.keys or KEYS:
            if key not in KEYS:
                parser.error(key)
            (render if p.bpy else main)(key, args.mode)
        if not p.bpy and args.mode == "movie" and not args.keys:
            reel()

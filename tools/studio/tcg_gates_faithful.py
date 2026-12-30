"""Articulated TCG gate studies for the existing SHP1 profile.

python -m tools.studio.tcg_gates_faithful            rebuild both bundles in Blender
python -m tools.studio.tcg_gates_faithful --compare  local PAK/ANM audit only

Source frame 1 is the exported resting state. Frame 2 is the open inspection pose.
All construction dimensions are in the GLB frame (+Z towards the viewer).
The reference reader is separate from authoring and never writes a retail mesh.
"""

from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import ocf_probe as probe
from tools.studio.parts import Kit
from tools.studio.capital import IRON, LIGHT, DARK, OXIDE


ROOT = Path(__file__).resolve().parents[2]
GATES = {"relay": "STARGATE", "mega_gate": "MEGAGATE"}
PRIVATE = ROOT / ".local/starbase-review"


def assembled_closed_reference(entries, pak):
    """Visible retail points with all three houses mounted, in model units."""
    key = {stem + ".PAK": key for key, stem in GATES.items()}[pak.upper()]
    return reference(entries, key, False).reshape(-1, 3)


def reference(entries, key, opened):
    """Pose visible surfaces in memory for inspection only."""
    stem = GATES[key]
    r = entries[stem + ".PAK"]
    meshes = probe.model(r, {})[0]
    anim = probe.config(entries[stem + ".ANM"])
    ids = dict(row for field, row in anim["DEFINES"] if field == "PART_DEFINE")
    angles = {}
    for frame in range(4 if opened else 1):
        for field, row in anim[f"GATE_OPEN_FRAME_{frame:02}"]:
            if field == "PART_DEST":
                angles[ids[row[0]]] = row[1:]
    lod = r.fields(56, "I")[0]
    block = r.fields(lod + 4, "I")[0]
    start = block + r.fields(block + 8, "I")[0]
    origins = {0: np.zeros(3)}
    matrices = {}
    result = []
    for i, mesh in enumerate(meshes):
        # PAK child offsets in the rigid part table are measured in bytes.
        base, parent, first = r.fields(start + i * 44, "I28xII")
        parent //= 44
        pivot = origins[i]
        matrix = probe.rotation(angles.get(i, (0, 0, 0)))
        offset = pivot
        if i:
            p, t = matrices[parent]
            offset = p @ pivot + t
            matrix = p @ matrix
        matrices[i] = matrix, offset - matrix @ pivot
        # The shared model reader has already added the neutral offsets.
        # Recover joint positions so that rotations act about the local pivot.
        count, at = r.fields(base + 60, "I20xI")
        for j in range(count):
            delta = np.array([r.fields(base + at + 12 * j, "3i")])
            origins[first // 44 + j] = pivot + probe.xyz(delta)[0]
        v, _, f, _, _ = mesh
        result.append((v[f[probe.visible(mesh)]] - pivot) @ matrix.T + offset)
    return np.concatenate(result)


def spine(k, mat, sections, bevel=0.08):
    """Radial box spar with a bevelled octagonal cross section."""
    rings = []
    for x, y, width, low, high in sections:
        c, h = 0.74 * width, 0.24 * (high - low)
        if k.group == "Bow":
            c, h = 0.32 * width, 0.45 * (high - low)
        if k.group == "Carriage":
            c, h = 0.09 * width, 0.39 * (high - low)
        base = 0.9 * width if k.group == "Carriage" else c
        rings.append(
            [
                (x, y + u, z)
                for u, z in (
                    (-base, low),
                    (base, low),
                    (width, low + h * 0.8),
                    (width, high - h * 1.68 if k.group == "Carriage" else high - h),
                    (c, high),
                    (-c, high),
                    (-width, high - h * 1.68 if k.group == "Carriage" else high - h),
                    (-width, low + h * 0.8),
                )
            ]
        )
    k.loft(mat, rings, bevel)


def hyper(k):
    """Adapt the cinematic bow and double-sided claw for the study's +Z axis."""
    k.group = "Bow"
    rows = [
        (0, 3.2, -5.8, 6, -29.45),
        (7.6, 2.61, -5.8, 6.06, -29.5),
        (9, 0.93, -5.05, 5.35, -27.76),
        (16.5, 0.29, -2.45, 2.75, -25.9),
        (16.9, 0.15, 0, 0.3, -26.25),
    ]
    k.shell(IRON, [(-a, *r) for a, *r in rows[:0:-1]] + rows, 0.08, 0.29)
    spine(
        k,
        LIGHT,
        [
            (-40.9, 0, 4.1, -0.1, 0.4),
            (-38, 0, 7.1, -3, 3.3),
            (-36.9, 0, 6.9, -5.65, 5.95),
            (-32, 0, 8.3, -5.7, 6),
            (-28, 0, 8.78, -4.3, 4.6),
        ],
        0.15,
    )
    for s in (-1, 1):
        k.beam("Drive", (-27, s * 8, 4.5), (-25.8, s * 16, 0.7), 0.34, 0.34)
        k.box(DARK, (-36, 0, s * 3.57), (3, 10, 0.9), 0.12)
        k.box("Lagoon", (-38, 0, s * 2.1), (1.65, 8, 1), 0.08)
        k.box("Pearl", (-40.36, 0, s * 0.47), (0.25, 6, 0.23))
        if k.fine:
            for j in range(-6, 7):
                k.box(IRON, (-36, j * 0.71, s * 4.05), (2.6, 0.38, 0.35), 0.04)
            for j in range(3):
                k.beam(
                    "Signal",
                    (-38, s * (4 + j * 0.5), 2.98),
                    (-35.3, s * (5 + j * 0.5), 4.55),
                    0.19,
                    0.15,
                )
            for j in range(7):
                k.box("Drive", (-26.57, s * (1 + j), 0), (0.19, 0.46, 2))
        # Inlaid strips along the flank armour.
        for t in (-1, 1):
            k.beam("Signal", (-36.7, t * 1.05, s * 5.7), (-31.9, t * 1.05, s * 5.9), 0.28, 0.32)
            k.beam("Copper", (-36.7, t * 1.49, s * 5.7), (-31.9, t * 1.49, s * 5.9), 0.22, 0.32)
            if k.fine:
                for j in range(6):
                    k.box(
                        DARK,
                        (-36.4 + j * 0.78, t * 1.86, s * (5.73 + j * 0.028)),
                        (0.56, 0.25, 0.29),
                        0.03,
                    )
    for body in k.bodies.values():
        body.points = [(x, y + 0.3, z) for x, y, z in body.points]
    k.group = "Knuckle"
    k.beam("Copper", (-34.2, 0.23, 5.65), (-30.5, 0.23, 10), 1, 1.25, 0.07)
    k.group = "Carriage"
    spine(
        k,
        IRON,
        [
            (-32, 0.18, 1.4, 5.9, 10.2),
            (-30.6, 0.18, 3.45, 6, 11.3),
            (-20.5, 0.17, 4, 8, 13.5),
            (-19.9, 0.17, 2, 11.6, 13.34),
            (-18.5, 0.17, 1.22, 11.55, 12.7),
            (-16.4, 0.17, 0.1, 10.95, 11.15),
        ],
    )
    k.drum("Copper", (-28, 0, 8.25), 1, 6.7, "y", 0.05, 24 if k.fine else 8)
    k.box("Lagoon", (-23, 0, 12.25), (3.8, 1.36, 0.75), 0.08)
    for s in (-1, 1):
        k.beam("Drive", (-29, s * 1, 10.94), (-20.6, s * 1.08, 13.07), 0.26, 0.25)
        k.beam(DARK, (-30, s * 3, 7.6), (-21, s * 3.85, 9.55), 0.38, 0.44, 0.05)
        if k.fine:
            for j in range(8):
                x = -28 + j * 0.94
                k.box(LIGHT, (x, s * 0.58, 11.67 + j * 0.21), (0.69, 0.65, 0.28), 0.05)
                k.box("Copper", (x, s * (3.34 + j * 0.084), 8.01 + j * 0.21), (0.22, 0.28, 0.58), 0.03)
    k.group = "Blade"
    spine(
        k, LIGHT, [(-21.8, 0, 1.78, 9.5, 11), (-15, 0, 1.55, 9.22, 10.18), (-5.65, 0, 1.5, 7.35, 8.35)]
    )
    for s in (-1, 1):
        k.beam("Lagoon", (-20, s * 1.6, 10), (-5.7, s * 1.45, 7.6), 0.27, 0.65)
        k.beam("Signal", (-19, s * 0.88, 10.78), (-5.7, s * 0.88, 8.36), 0.21, 0.19)
    spine(
        k,
        IRON,
        [
            (-6, 0, 1.5, 5.15, 8.2),
            (-4.85, 0, 8, 4.2, 5.05),
            (-3.06, 0, 5.4, 4.28, 6.15),
            (-3.35, 0, 1, 5, 7.36),
        ],
    )
    for j in (-1, 0, 1):
        k.box("Glass", (-3.92, j * 3.8, 6.14), (1.4, 3, 1.05), 0.13)
        k.box("Drive", (-3.88, j * 3.8, 6.73), (1.07, 2.6, 0.26), 0.05)
        if k.fine:
            for i in range(9):
                k.box("Copper", (-4.3, j * 3.8 - 1.2 + i * 0.3, 6.89), (0.29, 0.09, 0.12))
    if k.fine:
        for i in range(12):
            k.box(IRON, (-16 + i * 0.84, 0, 10.21 - i * 0.16), (0.61, 1.17, 0.42), 0.04)


def mega(k):
    k.group = "Nacelle"
    # Twin swept cowls protecting a recessed projector bank.
    for s in (-1, 1):
        rings = []
        for z, outer, inner, w in [
            (0, -103, -62, 28),
            (15, -90, -62, 25.8),
            (26, -81, -57, 21.3),
            (39, -62, -52, 5),
            (44.9, -58, -55, 2),
        ]:
            rings.append(
                [
                    (x, y * w, s * z)
                    for x, y in (
                        (outer, -0.66),
                        (outer * 0.69 + inner * 0.31, -1),
                        (inner - 2, -0.62),
                        (inner, 0),
                        (inner - 2, 0.62),
                        (outer * 0.69 + inner * 0.31, 1),
                        (outer, 0.66),
                    )
                ]
            )
        k.loft(IRON, rings, 0.42)
        k.beam("Drive", (-103, 0, 0), (-91, 0, s * 15), 1.6, 1.4)
        k.box("Pearl", (-57, 0, s * 44.6), (1.7, 3, 0.9), 0.12)
        for t in (-1, 1):
            k.beam(LIGHT, (-102, t * 15, 0), (-57, t * 1.7, s * 44), 3, 2, 0.3)
            k.beam("Drive", (-102, t * 12, 0), (-57, t * 0.8, s * 44), 1, 0.8)
            k.beam("Drive", (-86, t * 27, 0), (-57, t * 1.9, s * 44), 1.3, 1)
            if k.fine:
                for i in range(9):
                    k.box(DARK, (-98 + i * 4.15, t * 5, s * (6 + i * 4)), (3.9, 8, 2), 0.3)
                    k.box(LIGHT, (-98 + i * 4.15, t * 5, s * (6 + i * 4.0)), (3, 6, 2.6), 0.26)
        k.drum(DARK, (-68, 0, s * 26), 9, 12, "z", 0.3, 32 if k.fine else 10)
        k.ring("Drive", (-68, 0, s * 32), 8, 7, 1, "z", 0, 36 if k.fine else 10)
        k.drum("Glass", (-68, 0, s * 32), 6.7, 1, "z", 0, 24 if k.fine else 8)
    spine(k, LIGHT, [(-72, 0, 16, -14, 14), (-63, 0, 12, -14, 14), (-58, 0, 1, -3, 3)], 0.5)
    k.group = "Shoulder"
    k.shell(
        IRON,
        [
            (13.6, 1, -10, 6, -75),
            (21, 10, -15, 8, -74),
            (32, 13.7, -13, 10, -65.5),
            (36, 15, -13, 10, -60),
            (45, 11.5, -11, 10, -57),
            (56.8, 1, -10, 6, -53),
        ],
        0.32,
        0.21,
    )
    k.drum(OXIDE, (-73, 24, -3), 7, 20, "z", 0.34, 24 if k.fine else 8)
    for s in (-1, 1):
        k.beam(LIGHT, (-77, 22, s * 10 - 3), (-54, 51, s * 9 - 1), 7, 3, 0.33)
        k.beam("Drive", (-76, 22, s * 11.6 - 3), (-53, 51, s * 10.6 - 1), 1, 1)
        if k.fine:
            for i in range(11):
                k.box(
                    DARK, (-76 + i * 2.1, 24 + i * 2.5, s * 11.5 - 3 + i * 0.09), (1, 5, 1), 0.1, -0.68
                )
    k.group = "Elbow"
    spine(
        k,
        LIGHT,
        [(-47, 45, 6, -11, 1), (-36, 49, 7.2, -11, 2), (-24, 49, 7.45, -10, 2), (-7, 45, 7, -10, 1)],
        0.35,
    )
    for (g, _, _), body in k.bodies.items():
        if g == "Elbow":
            body.points = [(x - 0.11 * (z + 5), y - 0.21 * (z + 5), z) for x, y, z in body.points]
    k.beam(DARK, (-42, 50, 1), (-24, 50, 1), 6, 2, 0.3)
    k.beam("Signal", (-41, 50, 2), (-24, 50, 2), 1, 0.7)
    k.group = "Tendon"
    k.shell(
        OXIDE,
        [
            (8, 2, -9, -5, 14),
            (19, 2.5, -9, -5, 13.5),
            (29, 2.5, -9, -5, 10),
            (38, 2.5, -9, -5, 1),
            (47, 2.1, -9, -5, -9),
        ],
        0.13,
        0.21,
    )
    k.beam("Drive", (14, 12, -5), (13, 25, -5), 0.94, 0.7)
    k.group = "Iris"
    spine(
        k,
        IRON,
        [(-1, 6, 5, -10, -5), (1, 6, 6, -11, -5), (13, 4, 7, -12, -5), (17, 6, 3, -10, -5)],
        0.23,
    )
    k.drum(DARK, (9, 4, -8), 5, 8, "z", 0.16, 24 if k.fine else 8)
    k.drum("Drive", (9, 4, -8), 4, 8.5, "z", 0, 24 if k.fine else 8)
    if k.fine:
        for i in range(12):
            k.group = "Elbow"
            k.box(IRON, (-40 + i * 2.7, 46 if i < 7 else 44, 1.3), (1.9, 3, 1), 0.12)
            k.group = "Tendon"
            k.box(DARK, (14, 9 + i * 1.27, -7), (4.7, 0.47, 4.4), 0.08)


def swing(pivot, yaw=0, roll=0):
    result = np.eye(4)
    result[:3, :3] = probe.rotation((yaw, 0, roll))
    result[:3, 3] = pivot - result[:3, :3] @ pivot
    return result


def mechanisms(key):
    """End stops in assembly space. The two Hypergate racks share a hinge.

    See docs/cinematics-pilot.md for the 60 / 15 / 38.5 degree sequence.
    The larger mechanism folds in-plane before turning its projector.
    """
    if key == "relay":
        hinge = swing((-29.2, 0, 5.9), -60)
        return {
            "Knuckle": hinge,
            "Carriage": hinge @ swing((-21, 0, -16.3), -15),
            "Blade": hinge @ swing((-19.5, 0, -22.6), -38.5),
        }
    shoulder = swing((-26, -3.7, 0), roll=30)
    elbow = shoulder @ swing((-31.6, -2.5, 0), roll=40)
    tendon = elbow @ swing((-26, 8.4, 0), roll=60)
    return {
        "Shoulder": shoulder,
        "Elbow": elbow,
        "Tendon": tendon,
        "Iris": tendon @ swing((12.6, 5.9, -7), -60),
    }


def mounting(key, i, side):
    turn = swing((0, 0, 0), roll=i * 120)
    if side > 0:
        return turn
    flip = np.diag([1.0, 1 if key == "relay" else -1, -1, 1])
    flip[:3, 3] = [0.05, 0, 0.3] if key == "relay" else [0, 0.55, -0.1]
    return turn @ flip


def build(key, fine, opened=False):
    source = Kit(fine)
    (hyper if key == "relay" else mega)(source)
    kit = Kit(fine)
    actions = mechanisms(key)
    for i in range(3):
        for (group, mat, bevel), body in source.bodies.items():
            for side in (1, -1) if group in actions else (1,):
                xform = mounting(key, i, side)
                if opened and group in actions:
                    xform = xform @ actions[group]
                kit.group = f"{i + 1}{'A' if side > 0 else 'B'} {group}"
                points = np.array(body.points) @ xform[:3, :3].T + xform[:3, 3]
                kit.raw(mat, (points[:, [0, 2, 1]] * [1, -1, 1]).tolist(), body.faces, bevel)
    return kit


def triangles(kit):
    chunks = []
    for body in kit.bodies.values():
        points = np.array(body.points)[:, [0, 2, 1]] * [1, 1, -1]
        chunks.append(
            points[[[face[0], a, b] for face in body.faces for a, b in zip(face[1:], face[2:])]]
        )
    return np.concatenate(chunks)


def folder(key):
    return ROOT / "assets/studies" / key / "r01"


def dress(paints):
    from tools.studio import mega_gate, relay
    from tools.studio.capital import lamp

    if "Copper" in paints:
        relay.dress(paints)
        lamp(paints["Signal"], "54edff", 6)
        lamp(paints["Drive"], "9057ff", 5)
    else:
        mega_gate.dress(paints)


def author_gate(key, render):
    import bpy
    from mathutils import Matrix, Vector
    from tools.studio import author, mega_gate, picture, relay
    from tools.studio.contract import read_design

    target = folder(key)
    design = read_design(ROOT / "art" / (key + ".json"))
    tiling = relay.TILING if key == "relay" else mega_gate.TILING
    author.make_source(design, lambda fine: build(key, fine), tiling, dress)
    scene = bpy.context.scene
    scene.frame_end = 2
    scene.timeline_markers.new("Idle", frame=1)
    scene.timeline_markers.new("Transit", frame=2)
    actions = mechanisms(key)
    axes = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]])
    for level in ("near", "far"):
        for obj in bpy.data.collections[level].objects:
            name, group = obj.name.split(" | ")[0].split()
            if group not in actions:
                continue
            turn = mounting(key, int(name[0]) - 1, 1 if name[1] == "A" else -1)
            basis = axes @ turn
            move = basis @ actions[group] @ np.linalg.inv(basis)
            obj.rotation_mode = "QUATERNION"
            for frame, mat in enumerate((np.eye(4), move), 1):
                obj.matrix_basis = Matrix(mat)
                for prop in ("location", "rotation_quaternion"):
                    obj.keyframe_insert(data_path=prop, frame=frame)
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target / "source.blend"), compress=True)
    for level in ("far", "near"):
        # Hidden collections otherwise retain the last assigned open transform.
        bpy.data.collections[level].hide_viewport = False
        scene.frame_set(1)
        author.export_level(design, level, target / (level + ".glb"))
    index_ranges(key)
    bpy.data.collections["far"].hide_viewport = True
    scene.frame_set(2)
    author.export_level(design, "near", PRIVATE / (key + "_open.glb"))
    if not render:
        return
    # Place evaluated endpoint copies side by side, with the same scale and lighting.
    scale = 18 / (82 if key == "relay" else 207)
    for obj in list(bpy.data.collections["near"].objects):
        twin = obj.copy()
        twin.animation_data_clear()
        twin.matrix_basis = obj.matrix_basis.copy()
        scene.collection.objects.link(twin)
        twin.parent = None
        twin.location = twin.location * scale + Vector((9.3, 0, 0))
        twin.scale *= scale
    scene.frame_set(1)
    root = bpy.data.objects[key]
    root.scale *= scale
    root.location.x = -8.7
    bpy.context.view_layer.update()
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for card in prefs.devices:
        card.use = card.type == "OPTIX"
    if not any(card.use for card in prefs.devices):
        raise RuntimeError("OptiX unavailable")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 128
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.render.resolution_x = 3840
    scene.render.resolution_y = 2160
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(target / "review.png")
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    picture.environment(scene)
    camera = bpy.data.cameras.new("Study")
    camera.type = "ORTHO"
    camera.ortho_scale = 37
    scene.camera = author.item("Study", camera, scene.collection)
    scene.camera.location = (7, -40, 6)
    picture.look(scene.camera, Vector((-0.72, 0, 0)))
    bpy.ops.render.render(write_still=True)


def generate(key, render):
    import subprocess
    from PIL import Image
    from tools.studio import scrub

    PRIVATE.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            scrub.blender_path(),
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python",
            __file__,
            "--",
            key,
            str(int(render)),
        ],
        check=True,
    )
    scrub.clean(folder(key) / "source.blend")
    if render:
        path = folder(key) / "review.png"
        with Image.open(path) as image:
            clean = image.convert("RGB")
        clean.info.clear()
        clean.save(path)


def export_open(key, destination):
    """Re-export frame two from a clean checkout, independent of any draft runs."""
    import subprocess
    from tools.probe import blender_path

    subprocess.run(
        [
            blender_path(),
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            folder(key) / "source.blend",
            "--python-exit-code",
            "1",
            "--python",
            __file__,
            "--",
            "open",
            key,
            destination,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        timeout=300,
    )


def joint_index(name):
    mount, group = name.split(" | ")[0].split()
    house = int(mount[0]) - 1
    side = 2 * house + int(mount[1] == "B")
    if group in ("Bow", "Nacelle"):
        return 1 + house
    if group == "Knuckle":
        return 4 + side
    if group in ("Carriage", "Blade"):
        return 10 + side * 2 + int(group == "Blade")
    return 10 + side + 6 * ("Shoulder", "Elbow", "Tendon", "Iris").index(group)


def index_ranges(key, verify=False):
    """Match exported triangles to evaluated source objects before material merging."""
    import bpy
    from itertools import groupby
    from mathutils.kdtree import KDTree
    from tools.probe import accessor, unpack_glb

    bpy.context.scene.frame_set(1)
    for level in ("near", "far"):
        bpy.data.collections[level].hide_viewport = False
        bpy.context.scene.frame_set(1)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        owners = {}
        for obj in bpy.data.collections[level].objects:
            joint = joint_index(obj.name)
            ev = obj.evaluated_get(deps)
            mesh = ev.to_mesh()
            try:
                mesh.transform(bpy.data.objects[key].matrix_world.inverted() @ ev.matrix_world)
                for v in mesh.vertices:
                    x, y, z = v.co
                    owners.setdefault((x, z, -y), set()).add(joint)
            finally:
                ev.to_mesh_clear()
        tree = KDTree(len(owners))
        labels = list(owners.values())
        for i, v in enumerate(owners):
            tree.insert(v, i)
        tree.balance()
        path = folder(key) / (level + ".glb")
        raw = bytearray(path.read_bytes())
        doc, blob = unpack_glb(bytes(raw))
        rows = []
        for mesh in doc["meshes"]:
            prim, = mesh["primitives"]
            points = accessor(doc, blob, prim["attributes"]["POSITION"], "VEC3")
            joints = [set().union(*(labels[i] for _, i, _ in tree.find_range(v, 0.0002))) for v in points]
            acc = doc["accessors"][prim["indices"]]
            view = doc["bufferViews"][acc["bufferView"]]
            offset = len(raw) - len(blob) + view.get("byteOffset", 0) + acc.get("byteOffset", 0)
            dtype = {5123: "<u2", 5125: "<u4"}[acc["componentType"]]
            faces = np.frombuffer(raw, dtype, acc["count"], offset).reshape(-1, 3)
            ids = []
            for a, b, c in faces:
                joint, = joints[a] & joints[b] & joints[c]
                ids.append(joint)
            faces[:] = faces[np.argsort(ids, kind="stable")]
            ranges = [(j, 3 * len(list(g))) for j, g in groupby(sorted(ids))]
            if len(ranges) >= 28 or max(n for _, n in ranges) > 65535:
                raise ValueError("Gate material exceeds the rigid range table")
            rows.append("    {" + ", ".join(f"{{{j},{n}}}" for j, n in ranges) + "},")
        table = f"constexpr Range {key}_{level}[][28]={{\n" + "\n".join(rows) + "\n};"
        if verify:
            header = (ROOT / "tools/glide/gate_rig.h").read_text()
            if table not in header or raw != path.read_bytes():
                raise ValueError(f"Stale rigid ranges for {key} {level}")
        else:
            print(table)
            path.write_bytes(raw)


def compare():
    """Local inspection plate. Fit paired silhouettes to the same retail camera."""
    from PIL import Image, ImageDraw, ImageFont

    PRIVATE.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGB", (3840, 2160), "#080f19")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, text, size=28, color="#d8e7ef"):
        draw.text((x, y), text, fill=color, font=ImageFont.truetype("arial.ttf", size))

    label(50, 30, "TCG   /   TRANSIT SYSTEMS", 49)
    label(50, 101, "SILHOUETTE STUDY     •     2048 px orthographic masks     /     four-view mean", 29)
    label(2520, 60, "DECODED RETAIL   (LEFT)", 34, "#e4c094")
    label(3160, 60, "4K REMASTER   (RIGHT)", 34, "#75deff")
    with probe.retail() as entries:
        for index, key in enumerate(GATES):
            opened_path = PRIVATE / (key + "_open.glb")
            export_open(key, opened_path)
            for opened, path in enumerate((folder(key) / "near.glb", opened_path)):
                y = 174 + 493 * (2 * index + opened)
                ref = reference(entries, key, opened)
                candidate = probe.glb_triangles(path)
                scores = probe.scores(ref, candidate)
                mean = np.mean(list(scores.values()))
                title = ("HYPERGATE", "MEGA-GATE")[index] + (
                    "    /    OPEN" if opened else "    /    CLOSED"
                )
                print(title, scores, mean, flush=True)
                draw.rectangle((36, y, 3804, y + 58), fill="#172438")
                label(60, y + 11, title, 31)
                label(3450, y + 11, f"MEAN   {mean:.5f}", 31, "#adf5d0")
                for j, (name, view) in enumerate(probe.VIEWS.items()):
                    x = 40 + 940 * j
                    camera = probe.frame(ref, view, 1.15)
                    for n, tris in enumerate((ref, candidate)):
                        # mask() has a 16:9 sensor. Crop its sides, preserving the
                        # retail fit for the wider side and top projections.
                        basis, center, span = camera
                        cam = (basis, center, span * 16 / 9 / 1.15)
                        mask = probe.mask(tris, cam, 1024)
                        tile = Image.fromarray(mask[:, 181:843] * 255).resize(
                            (454, 395), Image.Resampling.LANCZOS
                        )
                        canvas.paste(
                            ("#e4c094", "#75deff")[n],
                            (x + 464 * n, y + 56, x + 464 * n + 454, y + 451),
                            tile,
                        )
                    label(x + 330, y + 443, f"{name.upper()}    {scores[name]:.5f}")
    canvas.save(PRIVATE / "wave20c_tcg_gates_compare.png")


if __name__ == "__main__":
    if "--" in sys.argv:
        if sys.argv[-2] == "verify-ranges":
            index_ranges(sys.argv[-1], verify=True)
        elif sys.argv[-3] == "open":
            import bpy
            from tools.studio import author
            from tools.studio.contract import read_design

            bpy.context.scene.frame_set(2)
            author.export_level(
                read_design(ROOT / "art" / (sys.argv[-2] + ".json")), "near", Path(sys.argv[-1])
            )
        else:
            author_gate(sys.argv[-2], bool(int(sys.argv[-1])))
    elif "--compare" in sys.argv:
        compare()
    else:
        for key in GATES:
            generate(key, "--draft" not in sys.argv)

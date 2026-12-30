"""Flatbed and roof cargo. Run python -m tools.studio.sistine_barge_v2 [--device OPTIX]."""

import argparse
from io import BytesIO
from math import radians
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import numpy as np

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.studio import library, sistine_chapel
from tools.studio.parts import Kit

NAME = "sistine_barge"
CARGO = "malkar_sistine_chapel"
BARGE_ROLL = np.array([[-0.246153, 0, 0.969231], [0, 1, 0], [-0.969231, 0, -0.246153]])
SHIFT = np.array([-10.1365, -19.0487, 6.2281])
H, D, G, S, Y, C = "Titanium", "Recess", "Gunmetal", "Hoist", "Safety", "Caution"
PAINT = {
    "Glass": ("314552", 0.48, 0.15, {"alpha": 0.82}),
    "Drive": ("Indicator", 0.2, 0.4, {"glow": 0.7}),
    "Signal": ("Indicator", 0.2, 0.4, {"glow": 1.5}),
    H: ("Deck", 0.55, 0.55, {"wear": "Deck MR"}),
    D: ("191b1d", 0.35, 0.67, {}),
    G: ("35363a", 0.58, 0.54, {}),
    S: ("5a5b5e", 0.62, 0.44, {}),
    Y: ("c89a2b", 0.42, 0.55, {}),
    C: ("Caution", 0.35, 0.61, {}),
}
SIDES = (-1, 1)


def cargo(fine):
    block = sistine_chapel.build(fine)
    for group, finish, points, faces, charts in block.skins:
        local = (
            points - sistine_chapel.RETAIL - sistine_chapel.RECENTER
        ) @ sistine_chapel.ROLL
        yield group, finish, local @ BARGE_ROLL.T + SHIFT, faces, charts


def hull(k):
    k.group = "Double bottom"
    k.shell(
        G,
        [
            (-99.346, 65, -33, -22),
            (-97.02, 66, -36.45, -22),
            (-93.2, 63, -41.236, -22),
            (-85.5, 62.4, -41.236, -22),
            (93.2, 62.4, -41.236, -22),
            (100.654, 54, -32, -22),
        ],
        0.18,
        0.18,
    )
    k.shell(
        H,
        [
            (-99.346, 67, -30, -21.75, -3),
            (-97.02, 68.335, -30, -21.75, -1.665),
            (-94, 70, -32, -21.75),
            (77, 70, -32, -21.75),
            (85, 70, -32, -21.236),
            (96, 70, -32, -21.236),
            (100.654, 55, -31, -21.236),
        ],
        0.16,
        0.14,
    )
    k.box(G, (-52.515, -101, -26.035), (14.97, 9.675, 13.69))
    k.box(D, (-52.515, -105.72, -26), (12, 0.2, 8))
    for i in range(5):
        k.box(S, (-57.3 + i * 2.4, -105.77, -26), (1.1, 0.12, 7))
    # Stern transom and long upper/lower lips leave two open bell recesses.
    for z in (-29.55, -22.7):
        k.shell(
            G,
            [
                (99.5, 53, z - 1, z + 1),
                (105.8375, 47.235, max(z - 0.41, -29.96), min(z + 0.45, -22.25), 0.055),
            ],
            0,
            0.12,
        )
    k.box(H, (0, 102.8, -26.1), (36, 6.075, 6.5), 0.2)
    for s in SIDES:
        k.box("Drive", (s * 16, 105.8, -26), (0.42, 0.07, 2))
        k.box("Glass", (s * 52.5, -85, -15.4), (3, 1, 0.6))
        k.box("Signal", (s * 52.5, -85, -15.08), (2, 0.45, 0.1))
        k.box(G, (s * 46.35, 102.8, -26.1), (1.65, 6.075, 6.4), 0.1)
        k.box(D, (s * 31.75, 100.92, -26.1), (27.5, 0.56, 5.8))
        for i in range(13):
            k.box(G, (s * (19.6 + 2 * i), 101.65, -26.1), (0.55, 1.3, 5.65), 0.09)
        k.box(S, (s * 31.75, 102, -26.1), (27.5, 0.8, 0.38))
        k.box(G, (s * 65, -1, -31), (10, 189, 12), 0.55)
        k.box(D, (s * 69.6, 0, -26), (0.8, 186, 3))
        for y in (-57, -13, 20, 68):
            k.group = "Impact shoes"
            k.shell(
                H,
                [
                    (y + d, w, bottom, -15.69, s * 65)
                    for d, w, bottom in [
                        (-13, 4.9, -39),
                        (-10, 6.1, -42.927),
                        (10, 6.1, -42.927),
                        (13, 4.9, -39),
                    ]
                ],
                0.16,
                0.14,
            )
            k.box(G, (s * 71, y, -28.9), (0.85, 19, 15), 0.35)
            for z in (-37, -21):
                k.box(S, (s * 71, y, z), (1.373, 19, 1.4), 0.18)
            if k.fine:
                for j in range(-3, 4):
                    k.box(D, (s * 71.45, y + j * 2.3, -29), (0.16, 1.45, 11))
                    k.box(S, (s * 71.54, y + j * 2.3, -29), (0.2, 0.45, 10))
                for d in (-8, 8):
                    k.box(Y, (s * 65, y + d, -15.65), (5.5, 0.65, 0.08))
        k.group = "Ballast rails"
        for x in (12, 48):
            k.box(H, (s * x, 3, -40), (15, 171, 2.47), 0.5)
            if k.fine:
                for j in range(-7, 8):
                    k.box(S, (s * x, 3 + j * 11, -41.13), (12, 0.6, 0.2))
        if k.fine:
            for j in range(-9, 10):
                k.box(S, (s * 69, j * 10, -25.8), (2, 1.1, 16), 0.12)
                k.box(G, (s * 31, j * 9, -41.13), (18, 8, 0.2), 0.06)


def deck(k):
    k.group = "Sunken cargo bed"
    # Leave the deep edge of the tilted nave clear down to -21.64.
    for a, b in [(-69, -21), (19, 66)]:
        k.box(G, ((a + b) / 2, -6, -19.2), (b - a, 183, 6.8), 0.25)
    k.box(H, (-1, -77.5, -19.1), (41, 42, 6.82), 0.22)
    for s in SIDES:
        k.box(H, (s * 54, -5, -19.1), (31, 178, 6.82), 0.2)
        k.box(G, (s * 47, -79, -15), (8, 12, 3.3), 0.34)
        k.box(C, (s * 47, -79, -13.288), (6, 10, 0.26))
        for x in (25, 34):
            k.box(H, (s * x, -79, -16), (8.7, 35, 0.82), 0.14)
            if k.fine:
                k.box(D, (s * x, -80, -15.56), (6, 17, 0.12))
                for i in range(12):
                    k.box(S, (s * x, -87.6 + i * 1.38, -15.42), (5.6, 0.68, 0.26), 0.08)
        for x in (23, 58):
            k.box(S, (s * x, 10, -16.2), (2, 141, 3.1), 0.18)
            k.box(D, (s * x, 10, -14.62), (0.72, 140, 0.12))
        for y in (-48, -23, 3, 29, 56, 73):
            k.box(G, (s * 18, y, -19), (6.5, 4, 5.8), 0.18)
            k.box(S, (s * 20, y, -16.6), (4, 5, 2.1), 0.12)
        if not k.fine:
            continue
        k.group = "Deck plating and lashings"
        for j in range(12):
            y = -55 + j * 12
            for x, w in [(30, 11), (46.8, 20), (63.9, 8)]:
                k.box(H, (s * x, y, -15.7), (w, 11.7, 0.48), 0.09)
                for a in SIDES:
                    for b in SIDES:
                        k.drum(
                            S,
                            (s * x + a * (w / 2 - 0.65), y + 5.18 * b, -15.43),
                            0.21,
                            0.14,
                            count=6,
                        )
            k.box(G, (s * 40, y - 5.9, -15.55), (33, 0.32, 0.52))
            k.box(D, (s * 34, y, -15.39), (2.2, 4, 0.16))
            k.ring(S, (s * 34, y, -15.25), 1.03, 0.57, 0.46, "x", count=12)
            k.box(Y, (s * 56, y, -15.43), (0.32, 8, 0.1))
            for x in (61, 66):
                k.box(S, (s * x, y, -15.44), (0.24, 10, 0.1))
        for j in range(9):
            k.box(G, (s * 6, -95 + j * 4, -15.67), (9, 0.6, 0.32))
        for j in range(8):
            k.box(H, (s * (4 + j * 8), 92, -21.34), (7.6, 10, 0.2))


def gantry(k, y, depth):
    k.group = "Forward press" if y < 0 else "Aft press"
    for x, w in [(-12, 4.2), (31.65, 11.1)]:
        k.box(G, (x, y, -17), (w, depth, 10), 0.24)
        k.box(H, (x, y, 14), (w * 0.75, depth * 0.78, 55), 0.32)
        for s in SIDES:
            face = y + s * (depth / 2 - 0.55)
            for a in SIDES:
                k.box(S, (x + a * (w / 2 - 0.46), face, 14), (0.92, 1.1, 54), 0.1)
            for j in range(5):
                dx = (w / 2 - 0.75) * (-1) ** j
                k.beam(
                    S,
                    (x - dx, face, -11 + j * 9),
                    (x + dx, face, -2 + j * 9),
                    0.77,
                    0.72,
                    0.08,
                )
            k.box(D, (x, face, 36), (w - 0.5, 1, 8), 0.22)
            k.drum(S, (x, face, 36), min(w * 0.39, 3.4), 1.12, "y", count=16)
            k.drum(G, (x, face, 36), min(w * 0.26, 2.3), 1.14, "y", count=12)
            if k.fine:
                for j in range(6):
                    k.drum(Y, (x, face, -10 + j * 8), 0.35, 1.17, "y", count=8)
        for z in (-11, 9, 30, 41.55):
            k.box(S, (x, y, z), (w, depth, 2.754), 0.015)
        k.box(C, (x, y, -8.4), (w - 0.1, depth - 0.15, 2.45), 0.08)
    k.box(H, (8.1, y, 35.5), (36.1, depth - 0.9, 8.6), 0.32)
    for s in SIDES:
        k.box(C, (8.1, y + s * (depth / 2 - 0.32), 35.35), (36, 0.64, 8.3), 0.11)
    for z in (31.55, 39.2):
        k.box(S, (8.1, y, z), (36.4, depth, 0.72), 0.08)
    k.box(G, (8.1, y, 39.85), (35.8, depth - 2, 1.2), 0.22)
    for x, foot in [(-3.5, 29.8), (8.2, 28.1), (15.2, 15)]:
        k.drum(G, (x, y, 31), 1.8, 4, count=12)
        k.drum(S, (x, y, (30 + foot) / 2), 1.23, 30 - foot, count=12)
        if x == 15.2:
            # The starboard pad bears on the steep pantile slope.
            k.beam(G, (12.5, y, 17.5), (14, y, 12.5), depth - 2, 2.15, 0.18)
        k.box(G, (x, y, foot), (4.5, depth - 2, 1.8), 0.24)
        k.box(Y, (x, y, foot + 0.7), (4.7, depth - 1.85, 0.53), 0.1)
    # Opposed horizontal hydraulic ram seats the ridge against the bed.
    k.drum(G, (24, y, 0.5), 2.45, 7, "x", count=16)
    k.drum(S, (19, y, 0.5), 1.43, 6, "x", count=16)
    k.box(G, (17, y, 0.5), (2.3, depth - 1, 7), 0.4)
    for s in SIDES:
        k.drum(S, (8.1, y + s * 2.2, 40.7), 0.51, 35, "x", count=8)
    if k.fine:
        for j in range(8):
            k.box(S, (-8 + j * 4.5, y, 40.6), (0.55, 6, 1.5), 0.09)
        for j in range(7):
            k.box(G, (31.65, y - 3 + j, 42.91), (8, 0.45, 0.03))


def build(fine):
    kit = Kit(fine)
    hull(kit)
    deck(kit)
    gantry(kit, -13.45, 9.3)
    gantry(kit, 47.62, 10.66)
    kit.skins = list(cargo(fine))
    return kit


def maps(folder):
    """Reuse the published special_mission_maps / sistine_fresco bake, including gutters."""
    from PIL import Image
    from tools.probe import unpack_glb
    from tools.studio.special_mission_maps import field

    source = library.location(library.specification(CARGO), library.BUNDLED)
    doc, blob = unpack_glb((source / "near.glb").read_bytes())
    for image in doc["images"]:
        view = doc["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        tile = Image.open(BytesIO(blob[start : start + view["byteLength"]])).convert(
            "RGB"
        )
        key = image["name"]
        if key.startswith("Fresco "):
            tile = tile.resize((512, 1024), Image.Resampling.LANCZOS)
        np.save(folder / key, np.asarray(tile))
    np.save(folder / "Indicator", np.full((8, 8, 3), [231, 155, 67], dtype="uint8"))
    rng = np.random.default_rng(1492)
    y, x = np.mgrid[:1024, :1024]
    stain = field(1024, 1024, 47, 1.4, 4, (6, 1))
    wear = 5 * field(1024, 1024, 41, 1.25, 3) + 3 * stain + rng.normal(0, 3, x.shape)
    u, v = x % 256, y % 512
    edge = np.minimum.reduce([u, v, 255 - u, 511 - v])
    wear += np.select([edge < 2, edge == 2, edge < 12], [-35, 20, -7], 0)
    bolt = (np.minimum(u, 255 - u) - 13) ** 2 + (np.minimum(v, 511 - v) - 13) ** 2
    wear += np.select([bolt < 12, bolt < 32], [22, -28], 0)
    deck_map = [82, 80, 79] + wear[..., None]
    np.save(folder / "Deck", np.clip(deck_map, 0, 255).astype("uint8"))
    mr = [0, 142, 147] + wear[::2, ::2, None] * [0, -1.6, 1.1]
    np.save(folder / "Deck MR", np.clip(mr, 0, 255).astype("uint8"))
    stripe = (x[:256, :256] + y[:256, :256]) % 256 < 128
    enamel = np.where(stripe[..., None], [200, 154, 43], [29, 29, 29])
    chips = wear[:256, :256, None]
    np.save(folder / "Caution", np.clip(enamel + chips * 1.5, 0, 255).astype("uint8"))


def author(out):
    """Build both levels in Blender from the prepared charts and metalwork."""
    import bpy
    from tools.studio import author as studio, special_mission_props as props

    spec = library.specification(NAME)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    images = {}
    finishes = {**props.FINISHES[CARGO], **PAINT}
    mats = {key: props.finish(key, row, out, images) for key, row in finishes.items()}
    root = studio.item(NAME, None, scene.collection)
    root["contract"], root["revision"] = spec["schema"], spec["revision"]
    anchors = bpy.data.collections.new("Anchors")
    scene.collection.children.link(anchors)
    for key, position in spec["anchors"].items():
        locator = studio.item("anchor." + key, None, anchors, root)
        locator.location = position
        locator.empty_display_type = "ARROWS"
    for level in ("near", "far"):
        kit = build(level == "near")
        group = bpy.data.collections.new(level)
        scene.collection.children.link(group)
        merged = {}
        for part, paint, points, faces, charts in kit.skins:
            verts, polys, uvs = merged.setdefault((part, paint), ([], [], []))
            offset = len(verts)
            verts.extend(points)
            polys.extend(tuple(offset + i for i in f) for f in faces)
            uvs.extend(charts)
        for (part, paint), data in merged.items():
            label = f"{part} | {paint} | {level}"
            mesh = props.skin_mesh(label, *data, mats[paint])
            studio.normals(studio.item(label, mesh, group, root))
        for (part, paint, radius), body in kit.bodies.items():
            label = f"{part} | {paint} | {level} {radius}"
            rate = 1 / 7 if paint == C else 1 / 32
            mesh = studio.part_mesh(label, body, mats[paint], rate)
            obj = studio.item(label, mesh, group, root)
            if radius:
                bevel = obj.modifiers.new("Edge radius", "BEVEL")
                bevel.width, bevel.segments = radius, 1
                bevel.limit_method, bevel.angle_limit = "ANGLE", radians(22)
                bevel.harden_normals = True
            studio.normals(obj)
        group.hide_render = group.hide_viewport = level == "far"
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    for level in ("near", "far"):
        studio.export_level(spec, level, out / (level + ".glb"))


def render(out, device):
    from tools.studio import picture

    picture.ANGLES["roof"] = (18, -10, 10)
    picture.ANGLES["vault"] = (-22, -4, 5)
    for file, view, w, h in [
        ("roof", "roof", 2560, 2160),
        ("vault", "vault", 2560, 1440),
        ("bow", "front", 1280, 720),
        ("stern", "rear", 1280, 720),
        ("catalog", "catalog", 490, 375),
        ("loadout", "loadout", 780, 1195),
        ("plan", "top", 1280, 1280),
    ]:
        picture.render(out / "near.glb", out / (file + ".png"), view, w, 48, device, h)


def main():
    from PIL import Image
    from tools.probe import blender_path
    from tools.studio import scrub

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=("build", "render"))
    parser.add_argument("--device", default="CPU")
    args = parser.parse_args()
    spec = library.specification(NAME)
    target = library.location(spec, library.BUNDLED)
    with tempfile.TemporaryDirectory(dir=target) as work:
        out = Path(work)

        def blender(action):
            subprocess.run(
                [
                    blender_path(),
                    "-b",
                    "-t",
                    "6",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
                    "--python",
                    __file__,
                    "--",
                    action,
                    work,
                    args.device,
                ],
                check=True,
            )

        files = []
        if args.only != "render":
            maps(out)
            blender("build")
            stats = library.verify_pair(out, spec)
            print([v["triangles"] for v in stats.values()])
            scrub.clean(out / "source.blend")
            files.extend(["source.blend", "near.glb", "far.glb"])
        else:
            (out / "near.glb").write_bytes((target / "near.glb").read_bytes())
        if args.only != "build":
            blender("render")
            plate = Image.new("RGB", (3840, 2160))
            plate.paste(Image.open(out / "roof.png"), (0, 0))
            plate.paste(
                Image.open(out / "vault.png").crop((640, 200, 1920, 920)), (2560, 0)
            )
            plate.paste(Image.open(out / "bow.png"), (2560, 720))
            plate.paste(Image.open(out / "stern.png"), (2560, 1440))
            plate.save(out / "review.png")
            for name in ("review", "catalog", "loadout", "plan"):
                scrub.clean(out / (name + ".png"))
                files.append(name + ".png")
        for name in files:
            # Windows may still be scanning the previous export.
            for attempt in range(10):
                try:
                    (out / name).replace(target / name)
                    break
                except PermissionError:
                    if attempt == 9:
                        raise
                    time.sleep(0.5)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        action, folder, device = sys.argv[sys.argv.index("--") + 1 :]
        if action == "build":
            author(Path(folder))
        else:
            render(Path(folder), device)
    else:
        main()

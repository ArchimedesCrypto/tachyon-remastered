"""Wave 49-C1. Run python -m tools.studio.hangars_core build [room ...] or review.

Room keys are europa, alpha, olympus and hellas. Both actions replace the
corresponding bundled r01 products. Review needs Blender 3.3 with OptiX.

Transcribed millimetre-rounded study2_CAD, features, materials and clearance
measurements. No archive dependency. All dimensions in the audit's Y-up frame.
The glTF +Y export undoes AXES exactly. No centring or fit: SHP1 to model
basis = packet_m_per_unit * identity, translation zero for both levels.
Pad anchors mark measured island AABB centres. Berth anchors project Study 53
sockets 1 through 5 onto the floor. The unmeasured sector boundaries,
equipment profiles and gallery are original procedural designs.
"""

import argparse
from dataclasses import dataclass
from math import cos, sin, radians
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

AXES = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
METRES_PER_UNIT = 1
OFFSET = (0, 0, 0)


@dataclass(frozen=True)
class Room:
    pak: str
    low: tuple
    high: tuple
    floor: float
    hub: tuple
    pads: tuple  # IPAD or OPADH xmin,zmin,xmax,zmax, ordered by azimuth
    berths: tuple  # XZ in pad order, excluding the facing target (socket 0)
    doors: tuple  # centre x,z and clear span by bay
    sill: float
    lintel: float
    palette: tuple  # shell, shutter, pad medians and accent
    probes: tuple  # clearance step 0, central eye then four surveyed berths

    @property
    def divisor(self):
        return 8 if self.pak == "GALHNGA" else 4


ROOMS = {
    "europa": Room(
        "AGTHANG",
        (-89.856, -42.157, -103.998),
        (116.277, 71.313, 37.152),
        0,
        (13.282, -66.441),
        (
            (-69.79, -64.273, -13.657, -19.675),
            (-52.067, -45.815, 1.399, 11.622),
            (-9.793, -35.399, 36.357, 13.554),
            (25.164, -45.815, 78.63, 11.622),
            (40.22, -64.273, 96.353, -19.675),
        ),
        (
            (-36.47889709472656, -49.34352111816406),
            (-17.623077392578125, -23.775619506835938),
            (13.558868408203125, -14.247573852539062),
            (43.861480712890625, -24.100448608398438),
            (63.18229675292969, -50.21479797363281),
        ),
        (
            (-83.124, -35.56, 36.46),
            (-45.609, 15.325, 36.26),
            (13.232, 35.416, 36.027),
            (72.618, 15.313, 36.26),
            (109.62, -35.427, 36.46),
        ),
        9.466,
        31.244,
        ((140, 136, 132), (68, 64, 64), (40, 44, 40), (144, 124, 64)),
        (
            (12.361, 5.143, -66.239),
            (-36.479, 5.156, -49.344),
            (-17.623, 5.156, -23.776),
            (13.559, 5.156, -14.248),
            (43.861, 5.156, -24.1),
        ),
    ),
    "alpha": Room(
        "HUBHANG",
        (-95.906, -54.667, -54.356),
        (96.778, 46.586, 93.753),
        0.016,
        (0.456, 0),
        (
            (-82.615, 2.168, -26.483, 46.767),
            (-64.893, 20.627, -11.427, 78.063),
            (-22.619, 31.042, 23.531, 79.995),
            (12.339, 20.627, 65.805, 78.063),
            (27.395, 2.168, 83.527, 46.767),
        ),
        (
            (-49.234832763671875, 17.870223999023438),
            (-29.961029052734375, 43.17521667480469),
            (0.963226318359375, 52.24681091308594),
            (31.449798583984375, 41.74946594238281),
            (50.52714538574219, 15.238052368164062),
        ),
        (
            (-88.657, 28.876, 45.594),
            (-54.839, 75.722, 45.594),
            (0.09, 93.753, 45.594),
            (55.277, 76.047, 45.594),
            (89.401, 29.366, 45.594),
        ),
        5.488,
        23.803,
        ((52, 56, 48), (128, 132, 128), (80, 60, 8), (120, 84, 20)),
        (
            (-0.672, 5, 0.117),
            (-49.235, 5.014, 17.87),
            (-29.961, 5.014, 43.175),
            (0.963, 5.014, 52.247),
            (31.45, 5.014, 41.749),
        ),
    ),
    "olympus": Room(
        "GALHNGA",
        (-108.237, -22.337, -138.214),
        (106.311, 57.795, 38.107),
        0,
        (-0.932, -66.742),
        (
            (-84.004, -64.575, -27.871, -19.976),
            (-66.659, -46.194, -12.815, 11.624),
            (-24.007, -35.7, 22.143, 13.253),
            (10.95, -46.194, 64.794, 11.624),
            (26.006, -64.575, 82.139, -19.976),
        ),
        (
            (-50.969329833984375, -50.62922668457031),
            (-32.11351013183594, -25.061325073242188),
            (-0.9315643310546875, -15.533279418945312),
            (29.371047973632812, -25.386154174804688),
            (48.69184875488281, -51.50050354003906),
        ),
        (
            (-101.874, -35.78, 43.27),
            (-63.999, 17.462, 43.33),
            (-0.679, 37.675, 43.249),
            (62.164, 17.138, 43.31),
            (100.001, -36.523, 41.47),
        ),
        4.535,
        24.792,
        ((80, 80, 88), (60, 56, 56), (60, 56, 56), (41, 115, 122)),
        (
            (-2.129, 4.984, -67.525),
            (-50.969, 4.997, -50.629),
            (-32.114, 4.997, -25.061),
            (-0.932, 4.997, -15.533),
            (29.371, 4.997, -25.386),
        ),
    ),
    "hellas": Room(
        "GALHNGB",
        (-77.304, -22.366, -93.728),
        (77.429, 40.592, 11.819),
        0.662,
        (0.062, -64.3),
        (
            (-75.571, -62.21, -24.777, -21.342),
            (-59.89, -45.302, -10.796, 7.213),
            (-21.454, -35.7, 21.454, 8.402),
            (10.992, -45.386, 60.086, 7.128),
            (24.974, -62.196, 75.696, -21.328),
        ),
        (
            (-45.148284912109375, -48.38470458984375),
            (-27.532867431640625, -26.1134033203125),
            (0.0227508544921875, -16.623855590820312),
            (27.929122924804688, -25.94329833984375),
            (45.1634521484375, -49.73030090332031),
        ),
        (
            (-72.192, -40.69, 33.091),
            (-44.542, -2.633, 33.091),
            (0, 11.819, 33.091),
            (44.739, -2.717, 33.091),
            (72.317, -40.676, 33.091),
        ),
        5.001,
        18.784,
        ((76, 76, 84), (52, 52, 56), (60, 56, 56), (47, 93, 106)),
        (
            (0, 5.648, -64.288),
            (-45.148, 5.66, -48.385),
            (-27.533, 5.66, -26.113),
            (0.023, 5.66, -16.624),
            (27.929, 5.66, -25.943),
        ),
    ),
}


def frame(angle):
    s, c = sin(radians(angle)), cos(radians(angle))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def stations(room):
    for i, (x, z, w) in enumerate(room.doors):
        yield np.array([x, 0, z]), frame(36 * (i - 2)), w


def directory(name):
    return ROOT / "assets" / "studies" / (name + "_hangar") / "r01"


def spec(name):
    room = ROOMS[name]
    anchors = {"eye": room.probes[0]}
    for i, (x, z, u, v) in enumerate(room.pads, 1):
        anchors[f"pad{i}"] = ((x + u) / 2, room.floor, (z + v) / 2)
    for i, (x, z) in enumerate(room.berths, 1):
        anchors[f"berth{i}"] = (x, room.floor, z)
    return dict(
        id=name + "_hangar",
        revision="r01",
        schema=1,
        units="m",
        axes={"forward": "+Z", "up": "+Y"},
        type="scenery-study",
        retail=dict(
            pak=room.pak + ".PAK",
            m_per_unit=METRES_PER_UNIT,
            offset=OFFSET,
            minimum=room.low,
            maximum=room.high,
        ),
        max_texture=1024,
        required_materials=list(finishes(room)),
        packet_m_per_unit=room.divisor,
        bounds_m=[
            max(b - a, abs(a) / 0.75, abs(b) / 0.75) + 0.001
            for a, b in zip(room.low, room.high)
        ],
        anchors={k: (AXES @ p).tolist() for k, p in anchors.items()},
        levels=[
            dict(id="near", triangles=95000, min_height_px=160),
            dict(id="far", triangles=9000, min_height_px=0),
        ],
    )


def finishes(room):
    return {
        **{
            k: (k, 0.4, 0.55, {"wear": "Mill"})
            for k in ("Wall", "Shutter", "Deck", "Frame", "Trim")
        },
        "Black": ("141922", 0.45, 0.55, {}),
        "Ivory": ("d9ddda", 0.32, 0.34, {}),
        "Safety": ("edac35", 0.3, 0.48, {}),
        "Stripe": ("Stripe", 0.3, 0.49, {}),
        "Arc": ("99efff" if room.pak != "HUBHANG" else "fff3cd", 0, 0.3, {}),
        "Pilot": ("ff6923", 0, 0.3, {}),
        "Port": ("Port", 0.1, 0.25, {"glow": 2.5}),
    }


def paint(room, folder):
    rng = np.random.default_rng(4901)
    for key, tone, size in zip(
        ("Wall", "Shutter", "Deck", "Trim", "Frame"),
        (*room.palette, (42, 47, 52)),
        (1024, 1024, 1024, 512, 512),
    ):
        y, x = np.indices((size, size))
        # Recess shadow, bright milled edge and rivet wells baked into each tile.
        pitch = size // (8 if key == "Deck" else 4)
        a, b = (x + (y // pitch % 2) * (pitch // 2)) % (pitch * 2), y % pitch
        d = np.minimum.reduce([a, b, 2 * pitch - 1 - a, pitch - 1 - b])
        ao = 1 - 0.52 * np.exp(-d / 3.0) - 0.22 * np.exp(-d / 14.0) + 0.33 * (d == 3)
        ao *= rng.uniform(0.89, 1.13, (9, 6))[
            y // pitch, (x + (y // pitch % 2) * (pitch // 2)) // (pitch * 2)
        ]
        holes = (np.minimum(a, 2 * pitch - 1 - a) - 9) ** 2 + (
            np.minimum(b, pitch - 1 - b) - 9
        ) ** 2
        noise = rng.normal(0, 3, x.shape) + rng.normal(0, 1.8, (size, 1))
        field = ao[..., None] * tone + noise[..., None]
        field[holes < 10] *= 0.34
        field[holes < 4] += 52
        field[
            (b > pitch - 19) & (b < pitch - 9) & (a > 24) & (a < 58) & (a % 6 < 3)
        ] *= 0.34
        np.save(folder / (key + ".npy"), field.clip(0, 255).astype("uint8"))
    np.save(
        folder / "Mill.npy",
        np.stack([0 * x, 160 + noise, 113 + noise * 2], axis=2).astype("uint8"),
    )
    y, x = np.indices((256, 256))
    np.save(
        folder / "Stripe.npy",
        np.where(((x + y) % 128 < 64)[..., None], (224, 153, 34), (24, 25, 26)).astype(
            "uint8"
        ),
    )
    panes = np.zeros((256, 256, 3))
    panes[:] = (24, 57, 74)
    panes[(y < 30) | (y > 211)] = (53, 108, 138)
    panes[(x % 64 < 5) | (y % 128 < 4)] = (8, 16, 25)
    panes[(y > 179) & (y < 193) & (x % 31 < 18)] = (253, 174, 72)
    panes[(y > 17) & (y < 25) & (x % 64 > 15)] = (172, 235, 255)
    np.save(folder / "Port.npy", panes.astype("uint8"))


def author(name, folder):
    import bpy
    from tools.studio.author import export_level, item
    from tools.studio.special_mission_props import finish, skin_mesh
    from tools.studio.hangars_core_kit import Kit

    room, design = ROOMS[name], spec(name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    images = {}
    mats = {k: finish(k, row, folder, images) for k, row in finishes(room).items()}
    for k in ("Arc", "Pilot"):
        shader = mats[k].node_tree.nodes.get("Principled BSDF")
        shader.inputs["Emission"].default_value = mats[k].diffuse_color
        shader.inputs["Emission Strength"].default_value = 6
    root = item(design["id"], None, scene.collection)
    root["contract"], root["revision"] = 1, "r01"
    root["pak"], root["packet_m_per_unit"] = room.pak, room.divisor
    anchors = bpy.data.collections.new("Anchors")
    scene.collection.children.link(anchors)
    for key, p in design["anchors"].items():
        item("anchor." + key, None, anchors, root).location = p
    for level in ("near", "far"):
        group = bpy.data.collections.new(level)
        scene.collection.children.link(group)
        for key, (points, faces, uv) in Kit(room, level == "near").build().items():
            label = level + " | " + key
            corners = np.asarray(points) @ AXES.T * METRES_PER_UNIT
            data = skin_mesh(label, corners.tolist(), faces, uv, mats[key])
            item(label, data, group, root)
        group.hide_render = group.hide_viewport = level == "far"
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "source.blend"), compress=True)
    for level in ("near", "far"):
        export_level(design, level, folder / (level + ".glb"))


def run(action, name, folder):
    from tools.probe import blender_path

    subprocess.run(
        [
            str(blender_path()),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            action,
            name,
            str(folder),
        ],
        cwd=folder,
        check=True,
    )


def build(name, folder):
    from tools.studio import scrub
    from tools.studio.contract import verify_pair
    from tools.studio.special_mission_props import install

    paint(ROOMS[name], folder)
    run("author", name, folder)
    stats = verify_pair(folder, spec(name))
    for k, row in stats.items():
        print(name, k, row["triangles"], row["minimum"], row["maximum"], flush=True)
    scrub.clean(folder / "source.blend")
    for file in ("source.blend", "near.glb", "far.glb"):
        install(folder / file, directory(name) / file, True)


def main():
    if "--" in sys.argv:
        action, name, folder = sys.argv[sys.argv.index("--") + 1 :]
        if action == "author":
            author(name, Path(folder))
        else:
            from tools.studio.hangars_core_review import render

            render(name, Path(folder))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "review"])
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    for name in args.names or ROOMS:
        if name not in ROOMS:
            parser.error(name)
        with tempfile.TemporaryDirectory() as tmp:
            if args.action == "build":
                build(name, Path(tmp))
            else:
                from tools.studio.hangars_core_review import review

                review(name, Path(tmp))


if __name__ == "__main__":
    main()

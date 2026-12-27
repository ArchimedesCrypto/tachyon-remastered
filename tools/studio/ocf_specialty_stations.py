"""Clean-room specialty station studies.

Run python -m tools.studio.ocf_specialty_stations build or compare.
The shared station kit handles habitats, communications and connecting spans.
Only the private comparison opens a textured reference scene. The builders
use component names, local dimensions and assembly frames in OCF units.
"""

from math import cos, sin, tau
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from tools.studio import ocf_probe as probe, ocf_starbases_b as base  # noqa: E402
from tools.studio.ocf_starbases_b import (  # noqa: E402
    SCALE,
    PRIVATE,
    STEEL,
    DARK,
    FACIA,
    TRIM,
    PAINT,
    stage,
    render,
    clean_review,
)

STATIONS = dict(
    atlantic_casino="ATLCITY",
    redship_casino="RCASINO",
    baron_hajod_station="HAJOD",
    halley_research="HALIRES",
    mad_pirate_station="MPIRATES",
)


class Specialty(base.Station):
    colony = False
    array = False

    def pad(self):
        self.square(STEEL, [(0, 175), (32, 166)])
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
        self.box("Drive", (0, 34, 0), (14, 5, 159))
        self.box("Signal", (0, 34, -99), (38, 5, 8))
        if self.fine:
            self.turn(DARK, [(31, 178), (35, 175)], 8, angle=tau / 16)
            self.turn(TRIM, [(34, 160), (36, 160), (36, 155), (34, 155)], 24, loop=True)
            for i in range(8):
                a = i * tau / 8
                self.box("Drive", (164 * cos(a), 36, 164 * sin(a)), (11, 4, 11))
            for x in (-50, 50):
                self.box(PAINT, (x, 36, 0), (16, 3, 142))
            self.box(PAINT, (0, 36, 0), (92, 3, 16))

    def tower(self):
        self.turn(
            FACIA, [(-67, 198), (32, 198), (33, 184), (67, 184)], 8, angle=tau / 16
        )
        if self.fine:
            for h, mat in [(-62, STEEL), (-42, PAINT), (4, "Glass"), (23, DARK)]:
                self.turn(mat, [(h, 200), (h + 9, 200)], 8, angle=tau / 16)
            for i in range(8):
                a = i * tau / 8
                for j in range(-4, 5):
                    self.box(
                        "Signal" if j % 3 else "Drive",
                        (
                            185 * cos(a) - j * 16 * sin(a),
                            9,
                            185 * sin(a) + j * 16 * cos(a),
                        ),
                        (6, 4, 6),
                    )

    def power(self, key):
        if key == "INODE3":
            self.turn(STEEL, [(0, 144), (28, 144), (53, 89), (95, 80)], 6)
        elif key == "IGENMID":
            self.turn(
                PAINT, [(-66, 30), (-30, 126), (30, 126), (66, 30)], 6, (0, 0, 30)
            )
        else:
            self.box(STEEL, (0, -55, 0), (268, 190, 255))
            self.box(DARK, (0, 41, 0), (90, 18, 405))
            for x in (-55, 55):
                self.loft(
                    FACIA,
                    [
                        [
                            (x + dx, y, z)
                            for y, z in [
                                (40, -174),
                                (225, -80),
                                (260, 0),
                                (225, 80),
                                (40, 150),
                            ]
                        ]
                        for dx in (-21, 21)
                    ],
                )
            if self.fine:
                for h in range(-125, 36, 30):
                    self.box(PAINT, (0, h, 0), (273, 8, 260))
                self.drum("Drive", (0, 183, 0), 38, 162, "x")

    def laboratory(self):
        self.box(FACIA, (0, 27, 0), (410, 449, 408))
        self.box(STEEL, (-332, -124, 0), (246, 140, 274))
        self.box(DARK, (-397, -71, 0), (365, 30, 282))
        self.box(PAINT, (0, 3, -270), (410, 42, 224))
        self.box(STEEL, (0, 128, 262), (180, 101, 135))
        self.box(STEEL, (-140, 121, 0), (340, 96, 410))
        self.box(DARK, (-167, 89, 0), (91, 133, 550))
        self.box(PAINT, (230, 11, 0), (83, 35, 180))
        self.box(TRIM, (-111, 277, 0), (10, 53, 12))
        if self.fine:
            for h in (-155, -61, 61, 176, 226):
                self.box(DARK, (0, h, 0), (423, 14, 422))
            for x in range(-165, 166, 55):
                self.box("Glass", (x, 129, 205), (36, 64, 6))
                self.box("Drive", (x, 95, 209), (28, 4, 4))
            self.turn(PAINT, [(250, 173), (264, 152)], 12)

    def pirate(self, key, size):
        if key == "PMED":
            for z in (-95, 95):
                self.loft(
                    FACIA,
                    [
                        [
                            (s * w, h, z + t * 79)
                            for s, t in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                        ]
                        for h, w in [(8, 200), (128, 151)]
                    ],
                )
            self.box(DARK, (0, 64, 0), (210, 128, 500))
            self.box("Glass", (0, 126, 0), (187, 10, 415))
            for x in (-94, 94):
                self.box(PAINT, (x, 130, 0), (18, 11, 464))
                self.box("Signal", (x, 136, 0), (8, 4, 324))
            if self.fine:
                for z in range(-195, 196, 30):
                    self.box(STEEL, (0, 133, z), (166, 6, 7))
        elif key.startswith("PCHUN"):
            for s in [1] if key[5] == "1" else [-1, 1]:
                self.loft(
                    STEEL,
                    [
                        [
                            (x, s * y, z)
                            for x, y in [
                                (-22.7, 9.4),
                                (22.7, 9.4),
                                (9.4, 22.7),
                                (-9.4, 22.7),
                            ]
                        ]
                        for z in (-size[2] / 2, size[2] / 2)
                    ],
                )
                if self.fine:
                    for z in [-size[2] / 6, size[2] / 6]:
                        self.box(DARK, (0, s * 17, z), (54, 33, 3))
                        self.box("Drive", (0, s * 34, z), (19, 3, 3))
        elif key == "PARM":
            self.loft(
                PAINT,
                [
                    [(s * w, y, z) for s, y in [(-1, lo), (1, lo), (1, hi), (-1, hi)]]
                    for z, w, lo, hi in [
                        (53, 58, -174, 218),
                        (105, 53, -144, 218),
                        (135, 49, -120, 23),
                        (180, 45, -115, -30),
                        (315, 32, -115, -61),
                        (380, 26, -115, -18),
                        (460, 16, -115, 3),
                        (462, 16, -115, -64),
                        (582, 6, -113, -60),
                    ]
                ],
            )
            if self.fine:
                self.box(DARK, (0, 148, 85), (114, 28, 71))
                self.box("Signal", (0, 217, 85), (70, 6, 32))
        elif key == "BRACK":
            for z in (-16, 24):
                self.box(DARK, (0, 18, z), (3, 38, 5))
            self.box(STEEL, (0, 4, 4), (3, 8, 45))

    def module(self, key, lo, hi):
        center = (lo + hi) / 2
        size = np.maximum(hi - lo, 1)
        if key == "INODE2":
            self.square(STEEL, [(0, 155), (58, 210), (133, 215), (168, 123)])
            self.turn(FACIA, [(154, 135), (286, 76), (332, 31)], 12)
            if self.fine:
                for h in (71, 112):
                    self.square(PAINT, [(h, 216), (h + 10, 216)])
                for h in range(180, 290, 22):
                    r = 217 - h * 0.5
                    self.turn("Glass", [(h, r), (h + 7, r - 3)], 12)
        elif key in ("ILPLTFRM", "ILPLATFM"):
            self.pad()
        elif key == "VBLDG":
            self.tower()
        elif key in ("IGENMID", "IGENTOP", "INODE3"):
            self.power(key)
        elif key == "IRESRCH":
            self.laboratory()
        elif key.startswith("PCHUN") or key in ("PMED", "PARM", "BRACK"):
            self.pirate(key, size)
        elif key == "ILANDBAY":
            self.box(STEEL, (0, -4, -38), (360, 61, 632))
            self.loft(
                FACIA,
                [
                    [
                        (s * w, h, z)
                        for s, h, w in [
                            (-1, 24, 178),
                            (1, 24, 178),
                            (1, 150, 115),
                            (-1, 150, 115),
                        ]
                    ]
                    for z in (-211, 210)
                ],
            )
            self.box("Glass", (0, 86, 211), (208, 75, 8))
            self.box("Drive", (0, 35, 217), (217, 7, 6))
            for x in (-205, 205):
                self.box(PAINT, (x, 7, -21), (86, 46, 270))
                if self.fine:
                    for z in range(-130, 121, 35):
                        self.box(DARK, (x, 34, z), (74, 10, 13))
        elif key == "VDOME":
            self.turn(
                "Glass", [(-50, 182), (-11, 161), (21, 122), (50, 5)], 8, angle=tau / 16
            )
        elif key == "VTOP":
            self.turn(PAINT, [(-3, 182), (0, 182)], 8, angle=tau / 16)
            self.turn(TRIM, [(-74, 3), (-30, 23)], 6)
        elif key == "HSTRIP":
            for x in (-274, 274):
                self.box(PAINT, (x, 0, 0), (14, 255, 185))
        elif key == "ASTRIP":
            for i in range(8):
                a = i * tau / 8

                def point(r, y):
                    return (r * cos(a), y, r * sin(a))

                self.beam(PAINT, point(220, 212), point(649, -144), 32, 32)
                self.beam("Signal", point(649, -144), point(570, -355), 19, 20)
        elif key == "RCTHRS":
            # Twin exhaust bells behind a common armored manifold.
            self.loft(
                STEEL,
                [
                    [
                        (x * w, y * h, z)
                        for x, y in [
                            (-1, -0.78),
                            (-0.7, -1),
                            (0.7, -1),
                            (1, -0.78),
                            (1, 0.78),
                            (0.7, 1),
                            (-0.7, 1),
                            (-1, 0.78),
                        ]
                    ]
                    for z, w, h in [
                        (-171, 51, 82),
                        (-120, 61, 94),
                        (146, 61, 94),
                        (245, 36, 42),
                    ]
                ],
            )
            for h in (-51, 33):
                self.drum(PAINT, (0, h, -209), 41, 146, count=16)
                if self.fine:
                    for z in (-267, -235, -203, -180):
                        self.drum(DARK, (0, h, z), 44, 9, count=16)
                    self.ring(TRIM, (0, h, -282), 41, 31, 9, count=16)
                    self.drum("Drive", (0, h, -283), 28, 4, count=16)
            if self.fine:
                for z in (-88, 96):
                    self.box(PAINT, (0, 0, z), (126, 151, 18))
                    self.box(DARK, (0, 0, z), (91, 194, 15))
                for side in (-1, 1):
                    for z in range(-60, 80, 18):
                        self.box(DARK, (side * 61, 0, z), (6, 95, 10))
                        self.box(TRIM, (side * 64, 0, z), (4, 74, 3))
        elif key.startswith(("VPNL", "VTOPR")):
            # Double-faced marquees with a row of chase lights around the inset.
            self.box(PAINT, center, size)
            if self.fine:
                w, h, d = size / 2
                for side in (-1, 1):
                    self.box(DARK, (side * w, 0, 0), (4, 1.65 * h, 1.72 * d))
                    for sign in (-1, 1):
                        self.box(
                            TRIM, (side * (w + 2), sign * h * 0.82, 0), (3, 4, 1.72 * d)
                        )
                        for j in range(-4, 5):
                            self.box(
                                "Drive" if j % 3 else "Signal",
                                (side * (w + 3), sign * h * 0.63, j * d * 0.18),
                                (4, 6, 6),
                            )
                    for j in (-1, 0, 1):
                        self.drum(
                            "Signal" if j else "Drive",
                            (side * (w + 2), 0, j * d * 0.45),
                            0.16 * d,
                            5,
                            "x",
                            count=8,
                        )
        elif key == "RCFRNT":
            self.turn(FACIA, [(-81, 81), (-40, 137), (0, 137), (42, 81)], 8, (0, 0, 90))
            self.box(DARK, (0, -20, -108), (145, 54, 247))
        elif key in ("BTURRET", "ITURRET"):
            self.turn(PAINT, [(0, 73), (41, 42)], 8, angle=tau / 16)
        else:
            super().module(
                {"BNODE1": "INODE1", "DOMEB_H": "IDOME", "IJNTV90": "IJOINT90"}.get(
                    key, key
                ),
                lo,
                hi,
            )


def build(parts, fine):
    """Reduce each module to dimensions before dispatching its CAD recipe."""
    kit = Specialty(fine)
    for part in parts.values():
        key = part["key"].split("-")[-1]
        if key.startswith(("HAL", "GAN", "MPR", "ALC")):
            key = key[3:]
        kit.group = key
        kit.origin = part["origin"]
        kit.matrix = part["matrix"]
        lo = np.min([m[0].min(0) for m in part["meshes"]], 0)
        hi = np.max([m[0].max(0) for m in part["meshes"]], 0)
        kit.module(key, lo, hi)
    return kit


def dress(materials, name):
    """Tiled hull plates, fasteners, vents and recessed cabin lights."""
    from tools.studio.finishes import brushed, rgb, texture
    import bpy

    accent = dict(
        atlantic_casino="986125",
        redship_casino="a82d28",
        baron_hajod_station="65485f",
        halley_research="276c79",
        mad_pirate_station="9b4125",
    )[name]
    y, x = np.mgrid[:1024, :1024]
    grain = brushed(1024)[:, :, 0]
    rng = np.random.default_rng(2157)
    p = x % 128
    q = y % 64
    edge = np.minimum.reduce([p, q, 127 - p, 63 - q])
    rivet = ((p % 112 - 8) ** 2 + (q % 48 - 8) ** 2) < 6
    for key, tint, metal in [
        (STEEL, "585754", 0.68),
        (FACIA, "767266", 0.42),
        (PAINT, accent, 0.5),
    ]:
        mat = materials[key]
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        shader = nodes["Principled BSDF"]
        selector = rng.random((16, 8))[y // 64, x // 128]
        window = (p % 16 > 4) & (p % 16 < 14) & (q > 25) & (q < 33) & (selector < 0.44)
        vent = (
            (p > 16) & (p < 85) & (q > 13) & (q < 51) & (q % 6 < 4) & (selector > 0.79)
        )
        tone = 0.8 + selector * 0.34 + grain * 0.105
        tone[edge == 0] *= 0.34
        tone[edge == 1] *= 1.24
        tone[rivet] *= 0.46
        tone[vent] *= 0.41
        tone[window] = 0.18
        tone[(p > 91) & (p < 119) & (q > 45) & (q < 50) & (selector > 0.53)] *= 1.38
        albedo = tone[:, :, None] * rgb(tint)
        shader.inputs["Base Color"].links[0].from_node.image = texture(
            key + " panels", albedo
        )
        mr = nodes.new("ShaderNodeTexImage")
        mr.location = (-860, -90)
        mr.image = texture(
            key + " surface",
            np.stack(
                [
                    np.ones_like(tone),
                    0.52 + grain * 0.12 + 0.1 * (1 - tone),
                    metal + 0.1 * (tone - 1),
                ],
                axis=2,
            )[::2, ::2],
            color=False,
        )
        split = nodes.new("ShaderNodeSeparateColor")
        split.location = (-430, -60)
        links.new(mr.outputs[0], split.inputs[0])
        links.new(split.outputs[1], shader.inputs["Roughness"])
        links.new(split.outputs[2], shader.inputs["Metallic"])
        if key == FACIA:
            lights = nodes.new("ShaderNodeTexImage")
            lights.location = (-550, -320)
            lit = window & (rng.random((16, 64))[y // 64, x // 16] > 0.42)
            lamps = np.where(
                (selector < 0.17)[:, :, None], rgb("ffbc58"), rgb("72dfff")
            )
            lights.image = texture("Occupied decks", lamps * lit[:, :, None])
            links.new(lights.outputs[0], shader.inputs["Emission"])
            shader.inputs["Emission Strength"].default_value = 1.6
    if name == "mad_pirate_station":
        lamp = materials["Signal"].node_tree.nodes["Principled BSDF"]
        lamp.inputs["Emission"].links[0].from_node.image = texture(
            "Approach beacons", np.full((32, 32, 3), rgb("ff1610"))
        )
        lamp.inputs["Emission Strength"].default_value = 2.2
    for img in list(bpy.data.images):
        if not img.users:
            bpy.data.images.remove(img)


def worker(name, action):
    import bpy
    from tools.studio import author, library

    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)
    out.mkdir(parents=True, exist_ok=True)
    with probe.retail() as entries:
        parts = probe.assemble(entries, spec["reference"], textured=action == "compare")
    ref = probe.triangles(parts)
    if action == "compare":
        for side in ("retail", "study"):
            if side == "retail":
                probe.preview(parts)
                geometry = ref
            else:
                bpy.ops.wm.open_mainfile(
                    filepath=str(out / "source.blend"), use_scripts=False
                )
                geometry = ref / SCALE
            for key, direction in probe.VIEWS.items():
                scene = stage(geometry, direction, 1280, 12)
                render(scene, PRIVATE / f"{name}_{side}_{key}.png")
        return
    author.make_source(
        spec,
        lambda fine: build(parts, fine),
        {m: 0.63 for m in spec["required_materials"]},
        lambda mats: dress(mats, name),
    )
    view = (1, 0.52, 0.43) if name == "mad_pirate_station" else probe.VIEWS["hero"]
    scene = stage(ref / SCALE, view, 3840, 128)
    if action == "draft":
        render(stage(ref / SCALE, view, 1280, 8), PRIVATE / (name + ".png"))
        return
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    render(scene, out / "review.png")
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))


def compare(names):
    """Keep decoded images and comparison sheets in the ignored review folder."""
    from PIL import Image, ImageDraw, ImageFont

    height = 72 + 720 * len(probe.VIEWS)
    sheet = Image.new("RGB", (2560, height * len(names)), "#101926")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=30)
    for row, name in enumerate(names):
        for col, side in enumerate(("retail", "study")):
            x = 1280 * col
            y = height * row
            label = ("Decoded reference", "4K remaster")[col]
            draw.text(
                (x + 24, y + 16),
                name.replace("_", " ").title() + "   /   " + label,
                font=font,
            )
            for key in probe.VIEWS:
                with Image.open(PRIVATE / f"{name}_{side}_{key}.png") as frame:
                    sheet.paste(frame, (x, y + 72))
                draw.text((x + 24, y + 88), key.upper(), font=font, fill="#80c6cb")
                y += 720
    stem = "specialty_stations" if set(names) == set(STATIONS) else "_".join(names)
    sheet.save(PRIVATE / f"wave21g_{stem}_compare.png")


def main(action, *names):
    import subprocess
    from tools.probe import blender_path
    from tools.studio import scrub, library

    if action not in ("draft", "build", "compare"):
        raise ValueError(action)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    for name in names or STATIONS:
        spec = library.specification(name)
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
            out, _ = library.audited(spec, library.BUNDLED)
            scrub.clean(out / "source.blend")
            clean_review(out / "review.png")
    if action == "compare":
        compare(names or STATIONS)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        import argparse

        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("action", choices=("draft", "build", "compare"))
        parser.add_argument(
            "names", nargs="*", metavar="STUDY", help=", ".join(STATIONS)
        )
        args = parser.parse_args()
        for name in args.names:
            if name not in STATIONS:
                parser.error(f"Unknown study {name!r}")
        main(args.action, *args.names)

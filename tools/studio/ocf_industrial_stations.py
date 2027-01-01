"""Run python -m tools.studio.ocf_industrial_stations stock|build|compare|sheet [study ...].

Only local bounds and placement transforms cross into the CAD builder.
Decoded imagery stays in the private review directory.
"""

from pathlib import Path
import sys
from math import tau
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from tools.studio import ocf_bora_fleet as mounts  # noqa: E402
from tools.studio import library, ocf_probe as probe, ocf_starbases_b as base  # noqa: E402
from tools.studio.ocf_starbases_b import STEEL, DARK, FACIA, TRIM, PAINT, PRIVATE  # noqa: E402
from tools.studio.parts import Kit  # noqa: E402

STATIONS = {
    "medical_facility": "MEDICAL1",
    "orbital_shipyard": "SHIPYRD1",
    "cassitor_station": "CASSTAT",
    "starbase_tower": "SPSTATN",
    "minelayer_vessel": "GENMINEL",
}


def measure(parts):
    for part in parts.values():
        if part["key"].startswith("GML") and mounts.live(part):
            continue
        # Restrict the dimensional survey to visible components.
        t = probe.triangles(
            {"module": dict(part, matrix=np.eye(3), origin=np.zeros(3))}
        )
        if t.size:
            yield (
                part["key"].split(".")[0],
                part["origin"],
                part["matrix"],
                t.min((0, 1)),
                t.max((0, 1)),
            )


def build(measurements, fine, scale):
    k = Industrial(fine)
    k.scale = scale
    k.colony = False
    k.array = False
    for key, k.origin, k.matrix, lo, hi in measurements:
        k.group = key
        k.enamel = "Vermilion" if key.startswith("MED") else "Ochre"
        if key.startswith("GML"):
            k.ship(key[3:], lo, hi)
        elif key.startswith("HSL") or key == "SPSPLOGO":
            k.patrol(key[3:], lo, hi)
        else:
            for prefix in ("MED", "SP3", "CASS_", "CASS-"):
                key = key.removeprefix(prefix)
            if key.startswith(("B", "CJOINT")) and not key.startswith(
                ("BEACN", "BMEDICAL")
            ):
                key = "I" + key[1:]
            k.works(key, lo, hi)
    return k


class Industrial(base.Station):
    def raw(self, finish, vertices, faces, bevel=0):
        points = np.asarray(vertices) @ self.matrix.T + self.origin
        Kit.raw(
            self,
            "Brass" if finish == PAINT else finish,
            (points[:, [0, 2, 1]] * [1, -1, 1] / self.scale).tolist(),
            faces,
        )

    def works(self, key, lo, hi):
        if key in ("ILPLTFRM", "IPLTFRM1"):
            self.square(STEEL, [(0, 176), (32, 148)])
            for x in (-1, 1):
                for z in (-1, 1):
                    self.box(self.enamel, (x * 173, 9, z * 173), (65, 18, 65))
            if self.fine:
                self.turn(DARK, [(31, 142), (33, 142)], 16)
                self.turn(
                    TRIM, [(33, 111), (34, 111), (34, 106), (33, 106)], 16, loop=True
                )
        elif key == "INODE3":
            self.loft(
                FACIA,
                [
                    [(-w, y, -101), (w, y, -101), (w, y, 104), (-w, y, 104)]
                    for y, w in [(0, 95), (95, 76)]
                ],
            )
            self.box(STEEL, (0, 19, 10), (270, 38, 94))
            if self.fine:
                for z in range(-80, 95, 27):
                    self.box(PAINT, (0, 95, z), (137, 3, 17))
                self.box("Glass", (0, 68, 105), (146, 13, 3))
        elif key == "IGENTOP":
            self.box(STEEL, (0, -75, 0), (272, 150, 254))
            self.loft(
                FACIA,
                [
                    [(-w, y, -d), (w, y, -d), (w, y, d), (-w, y, d)]
                    for y, w, d in [(0, 136, 174), (180, 136, 97), (236, 74, 71)]
                ],
            )
            for x in [-54, 54]:
                self.box(self.enamel, (x, 242, 5), (41, 40, 102))
            self.box(DARK, (0, 27, 177), (54, 54, 110))
        elif key == "ITURRET":
            self.turn(PAINT, [(0, 74), (41, 33)], 8, angle=tau / 16)
        elif key == "BMEDICAL":
            self.box(STEEL, (0, 69, 0), (211, 122, 500))
            for z in (-86, 86):
                self.loft(
                    FACIA,
                    [
                        [
                            (-w, y, z - 68),
                            (w, y, z - 68),
                            (w, y, z + 68),
                            (-w, y, z + 68),
                        ]
                        for y, w in [(9, 200), (130, 155)]
                    ],
                )
                if self.fine:
                    self.box(PAINT, (0, 130, z), (292, 4, 106))
                    for x in range(-117, 120, 26):
                        self.box(DARK, (x, 133, z), (14, 4, 77))
        elif key == "IDOMESHL":
            self.module(key, lo, hi)
            self.turn(PAINT, [(-30, 393), (35, 370)], 10)
        elif key == "INODE2":
            self.square(STEEL, [(0, 159), (65, 210), (137, 220), (175, 127)])
            self.turn(PAINT, [(174, 130), (302, 69), (332, 31)])
        elif key == "GENCAP":
            self.turn(STEEL, [(-310, 127), (-206, 193), (-138, 177)], 8, (0, 0, -20))
        elif key == "IRESRCH":
            self.box(FACIA, (64, 32, 0), (417, 299, 418))
            self.box(STEEL, (-115, -144, 0), (633, 109, 436))
            self.box(TRIM, (102, -120, 16), (116, 153, 470))
            self.box(STEEL, (0, 71, -240), (210, 85, 104))
            self.box(STEEL, (118, -46, -192), (139, 73, 75))
            self.box(FACIA, (15, -106, 243), (112, 186, 57))
            self.box(PAINT, (-115, 219, 165), (117, 76, 276))
            self.box(PAINT, (-180, 194, -132), (136, 32, 160))
            self.box(DARK, (-354, -77, 0), (455, 32, 272))
            self.box(PAINT, (-130, 166, 0), (156, 183, 143))
            self.box(STEEL, (0, 3, -270), (410, 52, 224))
            self.box(PAINT, (0, 109, 236), (180, 89, 102))
            for s in (-1, 1):
                self.box("Drive", (0, 142, s * 209), (376, 12, 10))
                self.box("Signal", (-178, 266, s * 119), (10, 63, 10))
            if self.fine:
                for i in range(-180, 181, 24):
                    self.box(TRIM, (i, 31, -288), (8, 5, 152))
                for y in range(-90, 126, 39):
                    self.box("Glass", (274, y, 0), (5, 11, 408))
        elif key == "MEDLOGO":
            self.box("Signal", (0, 0, 0), (89, 24, 4))
            self.box("Signal", (0, 0, 0), (24, 91, 4))
        else:
            self.module(key, lo, hi)

    def patrol(self, key, lo, hi):
        from tools.studio.ocf_starbases_a import sol

        if key.startswith("ASQR"):
            h = hi[1]
            for sign in (-1, 1):
                for axis in (0, 2):
                    p = [0, 0, 0]
                    d = [hi[0] - lo[0], 2 * h, hi[2] - lo[2]]
                    p[axis] = lo[axis] + 78 if axis == 0 else hi[axis] - 83
                    d[axis] = 156 if axis == 0 else 166
                    if sign == 1:
                        self.box(FACIA if axis else STEEL, p, d)
                    if self.fine or sign == 1:
                        for i, m in enumerate(
                            ["Glass", PAINT, "Drive", DARK, TRIM]
                            if self.fine
                            else ["Glass"]
                        ):
                            self.box(
                                m,
                                [p[0], sign * h * (0.68 - 0.12 * i), p[2]],
                                np.array(d) * [1.01, 0.028 if i != 2 else 0.009, 1.01],
                            )
                    if self.fine:
                        for j in range(-4, 5):
                            q = p.copy()
                            q[2 - axis] = j * 58
                            q[1] = sign * h
                            dims = [144, 6, 49] if axis == 0 else [49, 6, 150]
                            self.box(PAINT, q, dims)
                            q[1] += sign * 4
                            self.box(DARK, q, np.array(dims) * [0.73, 0.5, 0.72])
            self.box(self.enamel, (-196, h, 191), (60, 6, 57))
            self.box("Drive", (-197, h, 191), (46, 8, 44))
        elif key in ("ANODE", "AHUBC"):
            sol(self, "AGT" + key)
        elif key == "ARING":
            self.beam(STEEL, (0, -84, 86), (0, -31, 47), 414, 71)
            self.beam(PAINT, (0, -39, 49), (0, 74, -95), 94, 89)
        elif key == "AARM":
            self.loft(
                STEEL,
                [
                    [(-w, y, z), (w, y, z), (w, 45, z), (-w, 45, z)]
                    for z, w, y in [
                        (-90, 29, 16),
                        (34, 37, -9),
                        (65, 37, -45),
                        (90, 37, -45),
                    ]
                ],
            )
        else:
            self.works(key, lo, hi)

    def ship(self, key, lo, hi):
        if key.startswith("MINELAYERMID"):
            self.loft(
                STEEL,
                [
                    [
                        (x, y, z)
                        for x, y in [
                            (-46, -8),
                            (-35, -24),
                            (0, -31),
                            (35, -24),
                            (46, -8),
                            (46, 9),
                            (35, 27),
                            (0, 34),
                            (-35, 27),
                            (-46, 9),
                        ]
                    ]
                    for z in (-40, 40)
                ],
            )
            for s in (-1, 1):
                self.box(DARK, (s * 45, 0, 0), (6, 20, 80))
                self.box(self.enamel, (0, 3 + s * 29, 0), (14, 9, 80))
                self.box(FACIA, (0, 3 + s * 34, 0), (14, 11, 53))
                if self.fine:
                    for j in range(-30, 31, 15):
                        self.box(PAINT, (s * 48, 0, j), (1, 18, 12))
                        self.box("Signal", (s * 48.6, 0, j), (0.5, 2, 8))
                    for t in (-1, 1):
                        for j in (-26, 0, 26):
                            self.beam(
                                FACIA,
                                (s * 9, 2 + t * 30, j),
                                (s * 34, 2 + t * 25, j),
                                3,
                                21,
                            )
                    self.box(TRIM, (0, 3 + s * 40, 0), (9, 1, 43))
        elif key == "MINELAYERHEAD":
            for s in (-1, 1):
                self.loft(
                    FACIA,
                    [
                        [
                            (-w, 3 + s * a, z),
                            (w, 3 + s * a, z),
                            (w - 4, 3 + s * b, z),
                            (4 - w, 3 + s * b, z),
                        ]
                        for z, w, a, b in [
                            (-31, 39, 0, 28),
                            (26, 39, 4, 25),
                            (59, 31, 11, 15),
                        ]
                    ],
                )
                self.box("Glass", (s * 38, 3, 0), (3, 11, 41))
                self.box("Drive", (s * 24, 16, 59), (9, 2, 2))
        elif key == "MINELAYERENGINE":
            self.box(DARK, (0, 0, -5), (24, 57, 81))
            for s in (-1, 1):
                for t in (-1, 1):
                    self.box(PAINT, (s * 20, t * 22, -3), (23, 19, 77))
                    self.drum(STEEL, (s * 20, t * 22, -40), 9, 12, axis="z")
                    self.drum("Drive", (s * 20, t * 22, -46), 7, 1, axis="z")
        elif key == "FRIGATETOWER":
            self.turn(TRIM, [(-9, 1.7), (3, 1.1), (12, 0.25)], 4)
            self.box(PAINT, (0, 4, 0), (14, 0.9, 1))
            self.box("Signal", (0, 11, 0), (1, 2, 1))
        else:
            self.box(DARK, (lo + hi) / 2, hi - lo)


def dress(materials, name):
    # Reuse the panel shader, with brass cladding and separate safety enamel.
    palettes = {
        "medical_facility": "mystery_starbase",
        "orbital_shipyard": "frontier_starbase",
        "cassitor_station": "singularity_array",
        "starbase_tower": "colony_station",
        "minelayer_vessel": "frontier_starbase",
    }
    base.dress(dict(materials, Lagoon=materials["Brass"]), palettes[name])


def hull(name, parts, fine, scale):
    kit = build(measure(parts), fine, scale)
    if name == "minelayer_vessel":
        # Preserve the r01 beam with lateral aerials on the centre
        # section. The removed generators sat one section forward.
        kit.group = "Navigation aerials"
        kit.origin, kit.matrix = np.zeros(3), np.eye(3)
        for sign, reach in ((-1, 40.026355), (1, 41.335082)):
            kit.lathe(
                STEEL, (0, 1, -12), "x",
                [(sign * 37, .55), (sign * reach, .12)], count=8, loop=False,
            )
        mounts.sockets(kit, parts, DARK, scale)
    return kit


def worker(name, action):
    import bpy
    from tools.studio import author

    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)
    scale = spec["ocf_units_per_m"]
    with probe.retail() as entries:
        parts = mounts.assembly(entries, spec["reference"], textured=action == "stock")
    ref = probe.triangles(parts)
    if action in ("stock", "compare"):
        if action == "stock":
            probe.preview(parts)
        else:
            bpy.ops.wm.open_mainfile(
                filepath=str(out / "source.blend"), use_scripts=False
            )
            ref = ref / scale
        for key, direction in probe.VIEWS.items():
            base.render(
                base.stage(ref, direction, 960, 8),
                PRIVATE / f"{name}_{action}_{key}.png",
            )
        return
    author.make_source(
        spec,
        lambda fine: hull(name, parts, fine, scale),
        {m: 0.63 for m in spec["required_materials"]},
        lambda mats: dress(mats, name),
    )
    scene = base.stage(ref / scale, (0.87, 0.55, 0.48), 3840, 128)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))
    base.render(scene, out / "review.png")


def sheet():
    """Two rows per assembly, with matched cameras side by side."""
    from PIL import Image, ImageDraw, ImageFont

    board = Image.new("RGB", (4 * 960, len(STATIONS) * 1220), "#0a1420")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=28)
    for row, name in enumerate(STATIONS):
        for column, key in enumerate(probe.VIEWS):
            x = column % 2 * 1920
            y = row * 1220 + column // 2 * 610
            draw.text(
                (x + 22, y + 21),
                f"{name.replace('_', ' ').title()}  /  {key.upper()}",
                font=font,
                fill="#a5d8e6",
            )
            for index, (mode, label) in enumerate(
                [("stock", "Decoded reference"), ("compare", "4K remaster")]
            ):
                top = y + 70
                left = x + index * 960
                with Image.open(PRIVATE / f"{name}_{mode}_{key}.png") as frame:
                    board.paste(frame, (left, top))
                draw.text((left + 618, y + 21), label, font=font, fill="#ffffff")
    board.save(PRIVATE / "wave21h_industrial_stations_compare.png")


def main(action, *names):
    import subprocess
    from tools.probe import blender_path
    from tools.studio import scrub

    PRIVATE.mkdir(parents=True, exist_ok=True)
    if action == "sheet":
        return sheet()
    for name in names or STATIONS:
        if name not in STATIONS or action not in ("stock", "compare", "build"):
            raise ValueError((name, action))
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
            base.clean_review(out / "review.png")


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main(*sys.argv[1:])

"""Original station studies. Run python -m tools.studio.ocf_wave55_bases_b build PATH_TO_PAD_CSV [study ...].

Only survey dimensions, frame placements and landing-mark measurements enter CAD.
Use 'check' in place of 'build' to compare existing exports entirely in memory.
"""

import csv
from math import cos, sin, tau
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from tools.studio import library, ocf_probe as probe, ocf_starbases_b as base  # noqa: E402
from tools.studio.ocf_industrial_stations import (  # noqa: E402
    Industrial,
    measure,
    render_plates,
    finish_plates,
)
from tools.studio.ocf_starbases_b import DARK, FACIA, PAINT, PRIVATE, SCALE, STEEL, TRIM  # noqa: E402

STATIONS = {"independence_base": "INDPNDCE", "galspan_research": "GRSRCH1"}
COUNTS = {"INDPNDCE": 137, "GRSRCH1": 40}


def design(name):
    research = name == "galspan_research"
    return dict(
        schema=1,
        id=name,
        revision="r01",
        type="structure",
        units="m",
        label=name.replace("_", " ").title(),
        source="Original procedural CAD and PBR finishes at surveyed station frames",
        axes={"up": "+Y", "forward": "+Z"},
        reference=STATIONS[name] + ".OCF",
        ocf_units_per_m=SCALE,
        levels=[
            dict(id="near", min_height_px=165, triangles=120000),
            dict(id="far", min_height_px=0, triangles=9000),
        ],
        bounds_m=[5, 4, 5] if research else [18, 22, 14],
        max_texture=1024,
        required_materials=[
            STEEL,
            FACIA,
            DARK,
            TRIM,
            "Glass",
            "Drive",
            "Signal",
            "Brass",
        ],
        anchors={"dock.main": [0, 0, 141.85 / SCALE]}
        if research
        else {
            "berth.a": [172.019 / SCALE, -922.783 / SCALE, -1642.724 / SCALE],
            "berth.b": [172.945 / SCALE, 388.376 / SCALE, -1642.619 / SCALE],
        },
    )


def markings(path, stem):
    """Station-space centers and stroke gauges. No source imagery or face data."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["ocf"] != stem + ".OCF" or row["kind"] not in ("elbow", "guide"):
                continue
            center = tuple(float(row["retail_" + axis]) for axis in "xyz")
            size = tuple(float(row["span_gu_" + axis]) for axis in "xz")
            stroke = None
            if row["kind"] == "elbow":
                stroke = tuple(
                    float(row[key])
                    for key in (
                        "arm_u_x",
                        "arm_v_z",
                        "stroke_along_u_gu",
                        "stroke_along_v_gu",
                    )
                )
            yield center, size, stroke


class Station(Industrial):
    scale = SCALE
    colony = array = False
    enamel = "Brass"

    def habitat_block(self, lo, hi):
        # Keel outriggers carry a recessed promenade between two wedge decks.
        w = hi[0]
        d = hi[2]

        def wedge(mat, bottom, top, inset):
            self.loft(
                mat,
                [
                    [
                        (s * (w * r - inset), y, z)
                        for s, r, z in (
                            (-1, 0.676, lo[2] + inset),
                            (1, 0.676, lo[2] + inset),
                            (1, 1, d - inset),
                            (-1, 1, d - inset),
                        )
                    ]
                    for y in (bottom, top)
                ],
            )

        wedge(FACIA, -0.33 * w, 0.13 * w, 0.012 * w)
        wedge("Glass", 0.13 * w, 0.24 * w, 0.018 * w)
        roof = hi[1] - (0.0055 * w if self.fine else 0)
        wedge(STEEL, 0.24 * w, roof, 0)
        for s in (-1, 1):
            self.loft(
                DARK,
                [
                    [
                        (s * x, y, z)
                        for x, y in (
                            (0.60 * w, lo[1]),
                            (width, lo[1]),
                            (width, -0.32 * w),
                            (0.60 * w, -0.32 * w),
                        )
                    ]
                    for z, width in ((lo[2], 0.676 * w), (d, w))
                ],
            )
        if not self.fine:
            return
        wedge(PAINT, 0.111 * w, 0.133 * w, 0.004 * w)
        wedge(TRIM, 0.232 * w, 0.25 * w, 0.003 * w)
        for s in (-1, 1):
            for j in range(-6, 7):
                self.box(
                    DARK,
                    (j * 0.097 * w, 0.18 * w, s * 0.377 * w),
                    (0.013 * w, 0.12 * w, 0.026 * w),
                )
                self.box(
                    "Drive" if j % 4 else "Signal",
                    ((j + 0.42) * 0.097 * w, 0.207 * w, s * 0.379 * w),
                    (0.052 * w, 0.014 * w, 0.013 * w),
                )
            for j in (-5, -4, -3, 3, 4, 5):
                self.box(
                    STEEL,
                    (j * 0.107 * w, -0.103 * w, s * 0.376 * w),
                    (0.084 * w, 0.37 * w, 0.032 * w),
                )
                for y in (-0.18, -0.14, -0.10):
                    self.box(
                        TRIM,
                        (j * 0.107 * w, y * w, s * 0.391 * w),
                        (0.06 * w, 0.009 * w, 0.003 * w),
                    )
            for j in range(-5, 6):
                self.box(
                    DARK,
                    (j * 0.119 * w, roof, s * 0.208 * w),
                    (0.103 * w, 0.006 * w, 0.26 * w),
                )
                self.box(
                    FACIA,
                    (j * 0.119 * w, roof + 0.003 * w, s * 0.208 * w),
                    (0.089 * w, 0.005 * w, 0.232 * w),
                )
            hub = (0, -0.1 * w, s * 0.379 * w)
            self.drum(DARK, hub, 0.172 * w, 0.018 * w, count=24)
            self.ring(TRIM, hub, 0.155 * w, 0.131 * w, 0.026 * w, count=24)
            self.drum("Glass", hub, 0.108 * w, 0.023 * w, count=24)
            self.box(
                PAINT, (s * 0.71 * w, roof, 0.12 * w), (0.05 * w, 0.004 * w, 0.41 * w)
            )

    def bay(self):
        # Sloped apron, open hangar and split machinery fairings aft.
        self.loft(
            DARK,
            [
                [(-w, y, z), (w, y, z), (w, 35.29, z), (-w, 35.29, z)]
                for z, w, y in ((-275, 175, -34.8), (210, 175, -34.8), (280, 105, 34))
            ],
        )
        self.box(STEEL, (0, 29, -313), (106, 126, 86))
        self.box(FACIA, (0, 86, -225), (226, 126, 30))
        for s in (-1, 1):
            self.loft(
                STEEL,
                [
                    [
                        (s * x, y, z)
                        for x, y in ((151, 22), (175, 22), (115, 150), (93, 150))
                    ]
                    for z in (-210, 210)
                ],
            )
            self.loft(
                PAINT,
                [
                    [
                        (s * x, y, z)
                        for x, z in ((85, -263), (234, -356), (251, -321), (172, -201))
                    ]
                    for y in (-18, 31)
                ],
            )
            self.box(TRIM, (s * 148, 35, 4), (5, 1, 405))
            self.box(STEEL, (s * 64, 36, 238), (25, 1.9, 76))
            if self.fine:
                for z in range(-190, 200, 40):
                    self.beam(TRIM, (s * 171, 33, z), (s * 113, 148, z), 7, 6)
                    self.box("Drive", (s * 101, 133, z), (6, 6, 24))
        self.box(FACIA, (0, 141, 0), (228, 18, 420))
        self.box("Glass", (0, 100, -209), (202, 29, 3))
        if self.fine:
            for z in range(-180, 201, 60):
                self.box(STEEL, (0, 150, z), (187, 3, 50))
                self.box(DARK, (0, 152, z), (165, 2, 34))
                for x in range(-70, 71, 14):
                    self.box(TRIM, (x, 153, z), (8, 2, 27))

    def spindle(self):
        self.turn(
            STEEL,
            [
                (-90, 116),
                (-70, 116),
                (-18, 67),
                (18, 67),
                (70, 116),
                (90, 116),
                (90, 58),
                (-90, 58),
            ],
            12,
            loop=True,
        )
        self.turn("Glass", [(-16, 68), (16, 68), (16, 65), (-16, 65)], 24, loop=True)
        for s in (-1, 1):
            self.ring(PAINT, (0, 77 * s, 0), 117, 110, 8, axis="y", count=36)
            self.ring(TRIM, (0, 69 * s, 0), 116, 109, 4, axis="y", count=36)
            self.ring("Drive", (0, 16 * s, 0), 69, 65, 1.8, axis="y", count=48)
            if self.fine:
                for j in range(12):
                    a = j * tau / 12
                    self.beam(
                        TRIM,
                        (67 * cos(a), s * 16, 67 * sin(a)),
                        (116 * cos(a), s * 70, 116 * sin(a)),
                        5,
                        5,
                    )

    def crown(self, top):
        # An open approach throat above the lower pressure seal.
        profile = [(-30, 114), (0, 131), (21.57, 131)]
        profile += [(21.57, 56), (-30, 56)]
        self.turn(FACIA, profile, 12, angle=tau / 24, loop=True)
        self.ring(DARK, (0, 9, 0), 132, 125, 12, axis="y", count=36)
        if not top:
            self.drum(DARK, (0, 22.55, 0), 59, 2, axis="y", count=36)
        if self.fine:
            for r in (57, 114):
                self.ring(TRIM, (0, 21.57, 0), r + 2, r, 0.4, axis="y", count=60)
            for j in range(12):
                a = (j + 0.5) * tau / 12
                for r in (74, 87, 100):
                    self.drum(
                        STEEL, (r * cos(a), 21.58, r * sin(a)), 5, 1, axis="y", count=12
                    )

    def arm(self, duplicate):
        if duplicate:
            self.box("Signal", (0, 170, 191), (22, 5, 6))
            return
        self.loft(
            STEEL,
            [
                [(-w, y, z), (w, y, z), (w, y + h, z), (-w, y + h, z)]
                for z, w, y, h in (
                    (121, 2, 90, 6),
                    (126, 39, 95, 47),
                    (238, 22, 222, 36),
                )
            ],
        )
        self.beam(PAINT, (0, 136, 126), (0, 251, 237), 18, 8)
        if self.fine:
            for s in (-1, 1):
                self.beam(TRIM, (s * 37, 125, 127), (s * 21, 239, 237), 6, 9)
                self.beam("Drive", (s * 20, 139, 128), (s * 12, 246, 225), 3, 3)
                for j in range(6):
                    self.box(
                        DARK,
                        (s * (35 - j * 2.4), 138 + j * 16, 139 + j * 15),
                        (8, 9, 9),
                    )

    def knuckle(self):
        def rim(mat, y, h, f):
            self.loft(
                mat,
                [
                    [
                        (x * f, a, z * f)
                        for x, z in ((-51, -5), (-26, -40), (48, 2), (29, 41))
                    ]
                    for a in (y, y + h)
                ],
            )

        rim(FACIA, -43, 102, 1)
        rim(PAINT, 17, 9, 1.03)
        if self.fine:
            for y in (-33, -26, 31, 38):
                rim(DARK, y, 3, 1.02)
            self.turn(STEEL, [(58, 21), (62, 18)], 16)
            self.turn("Glass", [(62, 15), (66, 13), (69, 8), (70, 3)], 16)
            self.ring(TRIM, (0, 62, 0), 17, 14, 2, axis="y", count=24)

    def lights(self, marks):
        self.matrix, self.origin = np.eye(3), np.zeros(3)
        for (x, y, z), (w, d), stroke in marks:
            if stroke is None:
                self.group = "Approach guides"
                self.box("Signal", (x, y - 0.08, z), (w, 0.16, d))
                continue
            self.group = "Amber inlays"
            u, v, a, b = stroke
            # Two abutting runs per elbow, flush with the surveyed floor.
            self.box("Signal", (x + u * (w - a) / 2, y - 0.08, z), (w, 0.16, b))
            self.box("Signal", (x, y - 0.08, z + v * d / 2), (a, 0.16, d - b))


def build(frames, marks, fine):
    kit = Station(fine)
    arms = set()
    for key, kit.origin, kit.matrix, lo, hi in frames:
        kit.group = key
        if key in ("IHABMAIN", "GRS_GRESMID"):
            kit.habitat_block(lo, hi)
        elif key == "BLANDBAY":
            kit.bay()
        elif key in ("ICOMARAY", "INODE1"):
            height = 69 if key == "INODE1" else (142.5 if fine else 142)
            kit.matrix = kit.matrix @ np.diag([1, hi[1] / height, 1])
            kit.works(key, lo, hi)
        elif key == "GENCAP":
            kit.turn(STEEL, [(-332, 84), (-210, hi[0]), (-137, 172)], 8, (0, 0, -20))
        elif key == "GRS_GRESCENT":
            kit.spindle()
        elif key in ("GRS_GRESCORE", "GRA_GRESCNT2"):
            kit.crown(key == "GRA_GRESCNT2")
        elif key == "GRA_GRESSPIN":
            frame = tuple(kit.matrix.flat) + tuple(kit.origin)
            kit.arm(frame in arms)
            arms.add(frame)
        elif key == "GRS_GRESNUB":
            kit.knuckle()
        else:
            kit.works(key, lo, hi)
    kit.lights(marks)
    return kit


def dress(mats, name):
    from tools.studio.finishes import linear, rgb, texture

    research = name == "galspan_research"
    palette = (
        ("495f77", "a0afbc", "325f85", "cdd7e2")
        if research
        else ("514d49", "83796b", "ad7135", "c9b898")
    )
    base.dress(dict(mats, Lagoon=mats["Brass"]), name, palette)
    glass = mats["Glass"].node_tree.nodes["Principled BSDF"]
    glass.inputs["Base Color"].default_value = (
        *linear(rgb("80acda" if research else "234253")),
        1,
    )
    tint = rgb("bcccd4" if research else "fcd02c")
    lamp = mats["Signal"].node_tree.nodes["Principled BSDF"]
    lamp.inputs["Base Color"].default_value = (*linear(tint), 1)
    lamp.inputs["Emission"].links[0].from_node.image = texture(
        "Guidance", np.full((32, 32, 3), tint)
    )
    lamp.inputs["Emission Strength"].default_value = 2.1


def survey(name):
    stem = STATIONS[name]
    with probe.retail() as entries:
        parts = probe.assemble(entries, stem + ".OCF")
    frames = list(measure(parts))
    if len(frames) != COUNTS[stem]:
        raise ValueError("Unexpected assembly count")
    return frames, probe.triangles(parts)


def worker(name, table):
    import bpy
    from tools.studio import author

    spec = design(name)
    out = library.location(spec, library.BUNDLED)
    out.mkdir(parents=True, exist_ok=True)
    frames, ref = survey(name)
    marks = list(markings(Path(table), STATIONS[name]))
    if (
        len(marks) != (40 if name == "independence_base" else 24)
        or sum(m[2] is None for m in marks) != 24
    ):
        raise ValueError("Incomplete landing survey")
    author.make_source(
        spec,
        lambda fine: build(frames, marks, fine),
        {
            m: 1.4 if name == "galspan_research" else 0.72
            for m in spec["required_materials"]
        },
        lambda mats: dress(mats, name),
    )
    scene = base.stage(ref / SCALE, probe.VIEWS["hero"], 3840, 48)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))
    render_plates(scene, ref / SCALE, out)


def check(name):
    out, stats = library.audited(design(name), library.BUNDLED)
    _, ref = survey(name)
    for level, row in stats.items():
        candidate = probe.glb_triangles(out / (level + ".glb")) * SCALE
        scores = probe.scores(ref, candidate)
        print(
            name, level, row["triangles"], row["batches"], len(row["textures"]), scores
        )
        if min(scores.values()) < 0.90:
            raise ValueError("Silhouette mismatch")


def main(action, *args):
    from tools.probe import blender_path
    from tools.studio import scrub

    if action == "check":
        for name in args or STATIONS:
            check(name)
        return
    if action != "build" or not args:
        raise ValueError(__doc__)
    table, *names = args
    PRIVATE.mkdir(parents=True, exist_ok=True)
    for name in names or STATIONS:
        out = library.location(design(name), library.BUNDLED)
        with (PRIVATE / f"{name}_build.log").open("w") as log:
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
                    table,
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        scrub.clean(out / "source.blend")
        finish_plates(out)
        for path in out.glob("*.png"):
            scrub.clean(path)
        check(name)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main(*sys.argv[1:])

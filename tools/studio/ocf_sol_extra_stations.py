"""Original Sol station kits. Run python -m tools.studio.ocf_sol_extra_stations build|compare.

The builder only consumes names, placement transforms and module envelopes.
The shared comparison worker renders transient references in an unsaved scene.
"""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from tools.studio import (  # noqa: E402
    library,
    ocf_probe as probe,
    ocf_specialty_stations as specialty,
)
from tools.studio import ocf_starbases_b as base  # noqa: E402
from tools.studio.ocf_industrial_stations import Industrial, measure  # noqa: E402
from tools.studio.ocf_starbases_b import DARK, FACIA, PAINT, PRIVATE, SCALE, STEEL, TRIM  # noqa: E402

STATIONS = {"ganymede_station": "GANYMEDE", "mira_vista_shipyard": "MIRVISTA"}
PALETTES = {
    "ganymede_station": ("595957", "837c6c", "846044", "b5ac96"),
    "mira_vista_shipyard": ("475361", "77828a", "896d4d", "b6c7cc"),
}


class Sol(specialty.Specialty):
    enamel = PAINT

    def berth(self):
        """Recessed hangar with a ribbed roof, runway lights and approach markers."""
        self.box(STEEL, (0, -5, -38), (356, 59, 632))
        self.box(DARK, (0, 26, -38), (207, 5, 632))
        self.box("Glass", (0, 79, -365), (204, 110, 8))
        self.box(FACIA, (0, 138, 0), (239, 24, 416))
        for s in (-1, 1):
            self.loft(
                FACIA,
                [
                    [
                        (s * x, h, z)
                        for x, h in [(99, 23), (178, 23), (116, 147), (99, 147)]
                    ]
                    for z in (-210, 210)
                ],
            )
            self.box(PAINT, (s * 205, 7, -21), (86, 46, 270))
            self.box("Drive", (s * 93, 31, 162), (5, 5, 223))
            self.box("Signal", (s * 145, 28, 265), (11, 9, 11))
            if self.fine:
                for z in range(-180, 211, 39):
                    self.box(TRIM, (s * 97, 77, z), (6, 101, 6))
                    self.box(STEEL, (s * 57, 150, z), (107, 6, 9))
                    self.box("Drive", (s * 95, 114, z), (6, 5, 12))
                for z in range(-126, 121, 27):
                    self.box(DARK, (s * 205, 32, z), (66, 7, 15))
                for z in range(-69, 266, 22):
                    self.box(TRIM, (s * 61, 29, z), (4, 2, 13))

    def module(self, key, lo, hi):
        center, size = (lo + hi) / 2, hi - lo
        if key == "ILANDBAY":
            self.berth()
        elif key in ("INODE3", "IGENTOP"):
            Industrial.works(self, key, lo, hi)
            if key == "IGENTOP" and self.fine:
                for s in (-1, 1):
                    for y, z in [(44, 157), (94, 136), (144, 115)]:
                        self.box(DARK, (0, y, s * z), (98, 25, 16))
                        self.box(TRIM, (0, y, s * (z + 8)), (84, 8, 6))
                    self.beam(STEEL, (s * 82, 8, -176), (s * 82, 182, -98), 20, 16)
                    self.beam(STEEL, (s * 82, 8, 176), (s * 82, 182, 98), 20, 16)
                for z in range(-66, 67, 22):
                    self.box(TRIM, (0, 236, z), (56, 5, 9))
                for s in (-1, 1):
                    self.box("Drive", (s * 137, 72, 0), (4, 6, 185))
                    self.box(DARK, (s * 136, -68, 0), (7, 98, 202))
                    for z in range(-85, 86, 17):
                        self.box(PAINT, (s * 140, -68, z), (6, 80, 9))
        elif key == "YILPLTFR2":
            self.pad()
        elif key == "PIPE":
            self.drum(STEEL, center, 9, 61, axis="x", count=8)
            if self.fine:
                for x in (-24, 24):
                    self.drum(PAINT, (x, 0, 0), 11, 6, axis="x", count=8)
        elif key == "BEACONYEL":
            self.box(DARK, (0, 10, 0), (7, 20, 6))
            self.box("Signal", (0, 25, 0), (12, 14, 8))
        elif key == "IDECK":
            self.loft(
                FACIA,
                [
                    [
                        (x, y, z)
                        for x, y in [
                            (-33, -11),
                            (-12, -30),
                            (53, -30),
                            (53, 22),
                            (-33, 22),
                        ]
                    ]
                    for z in (-75, 75)
                ],
            )
            if self.fine:
                self.box(DARK, (49, -8, 0), (10, 21, 145))
                for z in range(-60, 61, 20):
                    self.box("Drive", (55, -6, z), (3, 6, 11))
                self.box(PAINT, (4, 22, 0), (26, 5, 142))
        elif key == "IRACK":
            self.box(STEEL, center, size)
            if self.fine:
                for z in (-19, 27):
                    self.box(TRIM, (0, 19, z), (7, 38, 5))
        elif key == "IPANEL":
            self.beam(PAINT, (0, 0, 4), (29, 48, 4), 11, 52)
            if self.fine:
                for z in (-15, 4, 23):
                    self.beam(DARK, (5, 0, z), (34, 46, z), 5, 4)
        elif key == "IFLAP":
            self.beam(TRIM, (0, 0, -10), (0, -23, 37), 37, 7)
            self.drum(DARK, (0, 0, -10), 5, 37, axis="x", count=8)
        elif key == "IARRAY":
            self.box("Glass", center, size)
            for x in (-41, 13, 67):
                self.box(TRIM, (x, 0, -29), (4, 6, 136))
        else:
            super().module(key, lo, hi)


def build(measurements, fine):
    kit = Sol(fine)
    for name, kit.origin, kit.matrix, lo, hi in measurements:
        kit.group = name.removeprefix("GAN")
        kit.module(kit.group, lo, hi)
    return kit


def worker(name, action):
    if action == "compare":
        specialty.worker(name, action)
        return
    import bpy
    from tools.studio import author

    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)
    out.mkdir(parents=True, exist_ok=True)
    with probe.retail() as entries:
        parts = probe.assemble(entries, spec["reference"])
    modules = list(measure(parts))
    author.make_source(
        spec,
        lambda fine: build(modules, fine),
        {m: 0.63 for m in spec["required_materials"]},
        lambda materials: base.dress(materials, name, palette=PALETTES[name]),
    )
    from tools.studio.starbase_docks import register

    register(name, parts)
    scene = base.stage(probe.triangles(parts) / SCALE, probe.VIEWS["hero"], 3840, 128)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    base.render(scene, out / "review.png")
    base.prepare_export()
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))


def sheet():
    from PIL import Image, ImageDraw, ImageFont

    height = 72 + 720 * len(probe.VIEWS)
    page = Image.new("RGB", (2560, height * len(STATIONS)), "#101926")
    draw = ImageDraw.Draw(page)
    font = ImageFont.load_default(size=30)
    for row, name in enumerate(STATIONS):
        for col, side in enumerate(("retail", "study")):
            x, y = 1280 * col, height * row
            label = ("Decoded retail reference", "4K remaster")[col]
            draw.text(
                (x + 24, y + 16),
                name.replace("_", " ").title() + "   /   " + label,
                font=font,
            )
            for key in probe.VIEWS:
                with Image.open(PRIVATE / f"{name}_{side}_{key}.png") as frame:
                    page.paste(frame, (x, y + 72))
                draw.text((x + 24, y + 88), key.upper(), font=font, fill="#80c6cb")
                y += 720
    page.save(PRIVATE / "wave28f_venus_sol_stations_compare.png")


def main():
    import argparse
    import subprocess
    from tools.probe import blender_path
    from tools.studio import scrub

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "compare"))
    action = parser.parse_args().action
    PRIVATE.mkdir(parents=True, exist_ok=True)
    for name in STATIONS:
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
    if action == "compare":
        sheet()


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main()

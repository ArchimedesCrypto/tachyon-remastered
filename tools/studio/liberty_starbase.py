"""Liberty and shared disputed-station authoring. Run with python -m tools.studio.liberty_starbase build or score."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import library, ocf_probe as probe, ocf_starbases_b as base

NAME = "liberty_starbase"
SCALE = base.SCALE
PALETTE = ("50483f", "927257", "b36a30", "deac61")


def liberty_parts(entries):
    """Resolve just the malformed tower link, without relaxing the OCF decoder."""
    cfg = probe.config(entries["SBASE_DB.OCF"])
    files = {key.upper(): filename.upper() for _, (key, filename, *_) in cfg["PAKS"]}
    parts = {}
    models = {}
    for group, fields in cfg.items():
        if not group.startswith("PART_"):
            continue
        row = dict(fields)
        key = files[row["PAK"][0].upper()]
        if key not in models:
            models[key] = probe.model(entries[key], {})
        meshes, sockets, _ = models[key]
        matrix = probe.rotation(row["ANGLES"]) * row["SCALE"][0]
        origin = np.zeros(3)
        if "ATTACH" in row:
            parent, a, b = row["ATTACH"]
            if (
                group == "PART_03"
                and key == "BDTWR.PAK"
                and parent.upper() == "DBS-BDBAY_000"
                and a == b == 2
                and len(sockets) == 1
            ):
                # BDBAY socket 2 exists. BDTWR has only the crown socket.
                b = 0
            origin = parts[parent.upper()]["sockets"][a] - matrix @ sockets[b]
        parts[row["NAME"][0].upper()] = dict(
            key=key,
            origin=origin,
            matrix=matrix,
            sockets=origin + sockets @ matrix.T,
            fields=row,
            meshes=meshes,
        )
    return parts


class Disputed(base.Station):
    def housing(self, mat, rows):
        """Horizontal sections (height, half width, aft and fore stations)."""
        self.loft(
            mat, [[(-w, y, a), (-w, y, b), (w, y, b), (w, y, a)] for y, w, a, b in rows]
        )

    def turret(self, short):
        self.turn("Ink", [(-1.74, 2.8), (-1, 3), (-0.5, 2.6)], 8)
        self.housing("Titanium", [(-0.6, 2.4, -2.6, 2), (0.9, 1.6, -1.9, 1)])
        length = 5.5 if short else 9.6
        for x in (-1.25, 1.25):
            self.box("Pearl", (x, 0, length / 2), (0.6, 0.6, length))
            if self.fine:
                self.drum("Ink", (x, 0, length - 0.5), 0.49, 1, count=12)
                self.box("Signal", (x, 0.51, 1.5), (0.25, 0.2, 1.7))

    def place(self, part):
        self.origin = part["origin"]
        self.matrix = part["matrix"]
        self.group = part["key"].split("-")[-1].split(".")[0]
        if self.group.startswith("FRGTRT"):
            self.turret(self.group.endswith("BD"))
        elif part["fields"]["TYPE"] != [11]:
            self.module(self.group)


class Liberty(Disputed):
    def end(self, mat, rows):
        self.loft(
            mat,
            [[(-w, y, a), (-t, y, b), (t, y, b), (w, y, a)] for y, w, t, a, b in rows],
        )

    def flank(self, mat, rows):
        self.loft(
            mat,
            [
                [(-r, y, -a), (-r, y, a), (-x, y, b), (-x, y, -b)]
                for y, r, a, x, b in rows
            ],
        )

    def bay(self):
        # Open T-shaped apron. Flight paths cross from both lateral hangars
        # to the negative-Z exit. Dimensions here are local to BDBAY.
        self.box("Deck", (8, -185, 352), (2430, 5, 1430))
        self.box("Deck", (8, -185, -924), (520, 5, 1120))
        for side in (-1, 1):
            self.box("Ink", (side * 1198, -52, 365), (32, 260, 1400))
            self.box("Titanium", (8 + side * 275, -60, -887), (22, 245, 1030))
            self.box("Signal", (8 + side * 208, -181, -932), (6, 2, 1070))
            self.box("Drive", (side * 720, -181, 520), (890, 2, 6))
            if self.fine:
                for i in range(14):
                    z = -1440 + i * 78
                    self.box("Pearl", (8 + side * 250, -58, z), (19, 244, 13))
                    self.box("Signal", (8 + side * 239, -51, z), (4, 95, 5))
                    self.box("Pearl", (8 + side * 185, -181, z), (29, 1, 6))
                    self.box("Drive", (side * 1160, -41, 55 + i * 61), (10, 20, 41))
                for x in range(360, 1150, 95):
                    for z in (103, 695):
                        self.box("Pearl", (side * x, -181, z), (59, 1.5, 7))
        self.box("Glass", (0, 37, 366), (2320, 26, 990))
        self.box("Ink", (8, 56, -720), (500, 23, 1180))

    def module(self, key):
        if key == "BDISBS":
            self.housing(
                "Titanium",
                [
                    (-1000, 727, -1008, 1008),
                    (-700, 727, -1008, 1008),
                    (-699, 637, -1008, 1008),
                    (-600, 637, -1008, 1008),
                ],
            )
        elif key == "BDISB":
            self.end(
                "Ceramic",
                [
                    (-1000, 727, 507, 1007, 1611),
                    (-700, 727, 507, 1007, 1611),
                    (-699, 637, 445, 1007, 1522),
                    (-600, 637, 445, 1007, 1522),
                ],
            )
        elif key == "BDISM":
            self.end(
                "Titanium",
                [
                    (-600, 727, 507, 1007, 1611),
                    (-126, 727, 507, 1007, 1611),
                    (-72, 641, 445, 803, 1522),
                    (0, 641, 445, 803, 1522),
                ],
            )
            if self.fine:
                for x in range(-420, 421, 84):
                    self.box("Lagoon", (x, -360, 1613), (64, 420, 9))
                    self.box("Ink", (x, -240, 1620), (56, 106, 10))
                    for y in range(-276, -200, 16):
                        self.box("Signal", (x, y, 1626), (38, 4, 3))
        elif key == "BDISSB":
            self.flank(
                "Titanium",
                [
                    (-600, 2000, 598, 726, 1008),
                    (-126, 2000, 598, 726, 1008),
                    (-72, 1889, 472, 641, 804),
                    (0, 1889, 472, 641, 804),
                ],
            )
            self.box("Ink", (-2012, -360, 0), (26, 420, 402))
            for y in range(-510, -175, 48):
                self.box("Titanium", (-2026, y, 0), (7, 22, 351))
                self.box("Signal", (-2031, y, 0), (4, 5, 238))
            if self.fine:
                for z in range(-530, 531, 48):
                    self.box("Ceramic", (-2003, -365, z), (11, 436, 42))
                    self.box("Pearl", (-2010, -512, z), (9, 19, 36))
                for i in range(17):
                    for side in (-1, 1):
                        x = 770 + i * 73
                        z = side * (1008 - (x - 727) * 0.322)
                        self.box("Ink", (-x, -345, z), (38, 450, 39))
                        self.box("Lagoon", (-x, -351, z), (28, 408, 48))
                        self.box("Signal", (-x, -184, z), (29, 14, 52))
        elif key == "BDISST":
            # Keep the inner edge of the battered wings outside both pads.
            def wing(y, r, a, x, b):
                # Subdivide the battered faces. The upper and lower rails
                # diverge, and a single diagonal would bury the stiffeners.
                rail = [
                    (-r + (r - x) * u, y, a + (b - a) * u)
                    for u in np.linspace(0, 1, 15)
                ]
                return (
                    rail
                    + [(-x, y, 560), (-1220, y, 540), (-1220, y, -400), (-x, y, -520)]
                    + [(u, y, -z) for u, y, z in reversed(rail)]
                )

            self.loft(
                "Ceramic",
                [
                    wing(*row)
                    for row in [
                        (0, 2000, 598, 727, 1008),
                        (700, 1817, 300, 639, 940),
                        (800, 1602, 200, 462, 819),
                    ]
                ],
            )
            self.box("Titanium", (-875, 674, 0), (814, 239, 1080))
            if self.fine:
                for side in (-1, 1):
                    for i in range(14):
                        u = (i + 0.5) / 14
                        a = (-2000 + 1273 * u, 0, side * (598 + 410 * u))
                        b = (-1817 + 1178 * u, 700, side * (300 + 640 * u))
                        self.beam("Titanium", a, b, 15, 24)
                        self.beam(
                            "Lagoon", np.array(a) * 0.32 + np.array(b) * 0.68, b, 23, 27
                        )
                for i in range(13):
                    z = (i - 6) * 43
                    self.beam("Ink", (-2000, 0, 1.94 * z), (-1817, 700, z), 15, 29)
        elif key == "BDIST":
            rows = [
                (0, 727, 506, 1007, 1605),
                (700, 639, 350, 940, 1354),
                (747, 558, 350, 884, 1252),
                (800, 462, 188, 819, 826),
            ]
            if self.matrix[0, 0] > 0:
                self.end("Ceramic", rows)
            else:
                for side in (-1, 1):
                    self.loft(
                        "Ceramic",
                        [
                            [
                                (side * u, y, z)
                                for u, z in [(158, a), (w, a), (t, b), (158, b)]
                            ]
                            for y, w, t, a, b in rows
                        ],
                    )
                self.housing("Titanium", [(0, 158, 1007, 1605), (290, 158, 980, 1500)])
                self.housing(
                    "Titanium",
                    [
                        (520, 158, 980, 1418),
                        (700, 158, 940, 1354),
                        (800, 158, 819, 826),
                    ],
                )
            if self.fine:
                for x in (-303, -255, 255, 303):
                    self.beam("Pearl", (x, 0, 1609), (x, 700, 1358), 10, 17)
        elif key == "BDISBC":
            self.housing(
                "Lagoon",
                [
                    (0, 265, 1560, 1605),
                    (37, 215, 1550, 1614),
                    (370, 206, 1420, 1493),
                    (490, 188, 1407, 1429),
                ],
            )
        elif key == "BDISTW":
            self.flank(
                "Titanium",
                [
                    (800, 1602, 200, 462, 819),
                    (922, 1587, 196, 468, 800),
                    (1075, 570, 459, 453, 462),
                ],
            )
            self.box("Lagoon", (-1508, 946, 0), (143, 65, 266))
            if self.fine:
                for i in range(11):
                    x = -1470 + i * 78
                    y = 940 + i * 11.5
                    self.box("Pearl", (x, y, 0), (24, 13, 316 + i * 28))
                    self.box("Ink", (x + 24, y, 0), (18, 11, 300 + i * 28))
        elif key == "BDISRF":
            self.end(
                "Ceramic",
                [
                    (800, 462, 460, 0, 819),
                    (922, 468, 468, 0, 800),
                    (1044, 538, 297, 0, 800),
                    (1075, 570, 570, 0, 459),
                    (1197, 363, 363, 0, 459),
                    (1205, 236, 236, 0, 459),
                ],
            )
            if self.fine:
                for x in range(-312, 313, 48):
                    self.box("Ink", (x, 1197, 235), (26, 9, 404))
                    self.box("Pearl", (x, 1203, 382), (18, 5, 35))
        elif key == "BDTWR":
            self.box("Titanium", (0, -27, 0), (680, 209, 436))
        elif key == "BDBAY":
            self.bay()
        else:
            raise ValueError(key)


def build(parts, recipe, fine):
    kit = recipe(fine)
    for part in parts.values():
        kit.place(part)
    return kit


def design(name, parts):
    dock = next(p for p in parts.values() if "DOCK" in p["fields"])
    index = dock["fields"]["DOCK"][0]
    liberty = name == NAME

    def anchor(v):
        return (v[[0, 2, 1]] * [1, -1, 1] / SCALE).round(8).tolist()

    return dict(
        schema=1,
        id=name,
        revision="r01",
        label="Liberty" if liberty else "Hellas",
        type="station",
        source="Original modular construction and finishes with measured socket placement",
        units="m",
        axes=dict(up="+Y", forward="+Z"),
        levels=[
            dict(id="near", min_height_px=165, triangles=120000),
            dict(id="far", min_height_px=0, triangles=9000),
        ],
        bounds_m=[27, 16, 22] if liberty else [15, 9, 15],
        max_texture=1024,
        required_materials="Deck Ceramic Ink Pearl Lagoon Titanium Glass Drive Signal".split(),
        anchors={
            "origin": [0, 0, 0],
            "dock.approach": anchor(dock["sockets"][index]),
            "dock.origin": anchor(dock["origin"]),
        },
        ocf_units_per_m=SCALE,
        reference="SBASE_DB.OCF" if liberty else "SBASE_DG.OCF",
        retail=dict(
            object="DISPUTB_STARBASE" if liberty else "DISPUTG_STARBASE",
            sector="DISP01" if liberty else "DISP08",
            parts=len(parts),
            dock=dock["fields"]["DOCK"],
        ),
        docking=dict(
            coordinates="Dock part local XYZ, OCF units",
            throat_min=[-131, -174, -1350] if liberty else [-48, 76, -341],
            throat_max=[144, 29, -388] if liberty else [48, 154, 1],
        ),
        placement_fields=["x", "y", "z", "yaw", "pitch", "roll", "scale"],
        placements={
            key: [
                *part["origin"].round(6).tolist(),
                *part["fields"]["ANGLES"],
                part["fields"]["SCALE"][0],
            ]
            for key, part in parts.items()
        },
    )


def worker(spec, parts, recipe, palette, folder, scratch):
    import bpy
    from tools.studio import author
    from tools.studio.finishes import FINISHES

    FINISHES["Deck"] = ("788796", 0.49, 0.63)
    faction = "bora" if recipe is Liberty else "galspan"
    author.make_source(
        spec,
        lambda fine: build(parts, recipe, fine),
        {
            key: SCALE / 32 if key == "Deck" else 0.59 if faction == "bora" else 1.2
            for key in spec["required_materials"]
        },
        lambda mats: base.dress(mats, faction, palette),
    )
    ref = probe.triangles(parts) / SCALE
    base.stage(ref, (0.52, 0.38, -1), 3840, 64)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "source.blend"), compress=True)
    base.prepare_export()
    for level in ("near", "far"):
        author.export_level(spec, level, folder / (level + ".glb"))
    bpy.ops.wm.open_mainfile(filepath=str(folder / "source.blend"), use_scripts=False)
    base.render(bpy.context.scene, folder / "review.png")
    for label, direction in {
        **probe.VIEWS,
        "port": (-1, 0.24, -0.5),
        "stern": (-0.4, -0.4, 1),
        "keel": (0.7, -0.6, -1),
        "bow": (0, 0, -1),
    }.items():
        base.render(
            base.stage(ref, direction, 3840 if label == "top" else 1920, 24),
            scratch / (label + ".png"),
        )


def plates(folder, scratch):
    from PIL import Image, ImageDraw, ImageFont

    base.clean_review(folder / "review.png")
    with Image.open(scratch / "top.png") as im:
        im.convert("RGB").save(folder / "plan.png")
    for label, views in [
        ("sheet", ["hero", "front", "side", "top"]),
        ("turnaround", ["bow", "port", "stern", "keel"]),
    ]:
        image = Image.new("RGB", (3840, 2160))
        for i, key in enumerate(views):
            x, y = i % 2 * 1920, i // 2 * 1080
            with Image.open(scratch / (key + ".png")) as im:
                image.paste(im.resize((1920, 1080)), (x, y))
            ImageDraw.Draw(image).text(
                (x + 35, y + 26),
                key.upper(),
                font=ImageFont.load_default(size=32),
                fill="#90d8d5",
            )
        image.save(folder / (label + ".png"))


def main(name, recipe, palette, script):
    from tools.studio import scrub
    from tools.probe import blender_path

    with probe.retail() as entries:
        parts = (
            liberty_parts(entries)
            if name == NAME
            else probe.assemble(entries, "SBASE_DG.OCF")
        )
    spec = design(name, parts)
    folder = library.location(spec, library.BUNDLED)
    if "bpy" in sys.modules:
        worker(spec, parts, recipe, palette, folder, Path(sys.argv[-1]))
    elif sys.argv[1:] == ["score"]:
        for level in ("near", "far"):
            print(
                level,
                probe.scores(
                    probe.triangles(parts),
                    probe.glb_triangles(folder / (level + ".glb")) * SCALE,
                ),
            )
    elif sys.argv[1:] in (["build"], ["build", "--replace"]):
        folder.mkdir(exist_ok=True, parents=True)
        (library.ROOT / "art" / (name + ".json")).write_text(
            json.dumps(spec, indent=2) + "\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(
                [
                    blender_path(),
                    "-b",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "-P",
                    script,
                    "--",
                    tmp,
                ],
                check=True,
            )
            plates(folder, Path(tmp))
        scrub.clean(folder / "source.blend")
        library.audited(spec, library.BUNDLED)
    else:
        raise SystemExit("Expected build or score")


if __name__ == "__main__":
    main(NAME, Liberty, PALETTE, __file__)

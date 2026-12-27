import copy
import json
from pathlib import Path
import struct
import tempfile
import unittest
import zlib

from tools.probe import unpack_glb
from tools.studio.contract import AssetError, inspect_glb, read_design, verify_pair, png_size

ROOT = Path(__file__).resolve().parents[1]


def glb(doc, blob):
    description = json.dumps(doc, separators=(",", ":")).encode()
    description += b" " * (-len(description) % 4)
    return (
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(description) + len(blob), len(description), b"JSON")
        + description
        + struct.pack("<I4s", len(blob), b"BIN\x00")
        + blob
    )


class StaticProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = read_design(ROOT / "art/kite.json")
        cls.level = cls.spec["levels"][1]
        cls.folder = ROOT / "assets/studies/kite/r01"
        cls.doc, cls.blob = unpack_glb((cls.folder / "far.glb").read_bytes())

    def test_committed_pairs_and_review_resolution(self):
        for name, batches in (
            ("bora_dagger", 10),
            ("hajod_fighter", 9),
            ("cassitor_drone", 9),
            ("star_patrol_capital", 10),
            ("nav_buoy", 5), ("cargo_crate", 5), ("asteroid_green", 1), ("asteroid_brown", 1),
            ("asteroid_ice", 5), ("asteroid_grey", 3), ("space_junk", 5),
            ("star_patrol_enforcer", 8), ("shuttle_medium", 9), ("luxury_liner", 9), ("merc_dart", 8),
            ("kite", 9), ("relay", 9), ("sable", 8), ("tern", 10), ("ibis", 10), ("haven", 11),
            ("poseidon", 8), ("pegasus", 8), ("phoenix", 8), ("archangel", 8),
            ("cutlass", 11), ("mace", 10), ("battleaxe", 9), ("claymore", 10),
            ("warhammer", 10), ("bora_frigate", 9), ("bora_destroyer", 9), ("galspan_destroyer", 8),
            ("bora_cruiser", 9), ("galspan_cruiser", 8),
            ("bora_station", 10), ("galspan_station", 9), ("colony_station", 9),
            ("bora_carrier", 9), ("galspan_carrier", 8),
            ("bora_miner", 9), ("galspan_miner", 8), ("science_vessel", 9),
            ("light_freighter", 9), ("void_pirate", 8), ("merc_corvus", 8), ("baronial_shuttle", 9),
            ("accelerator_ring", 9),
            ("cargo_medical", 9),
            ("credit_dropoff", 9),
            ("tunnel_asteroid", 10),
            ("mega_gate", 8), ("worker_drone", 9), ("comms_satellite", 9),
            ("gun_platform", 9), ("repair_platform", 9), ("laser_mine", 10),
            ("pirate_manta", 8), ("pirate_shrike", 8), ("pirate_demon", 8), ("merc_piranha", 9),
            ("space_torpedo", 8), ("space_mine", 8), ("powerup_core", 8),
            ("medical_facility", 9), ("orbital_shipyard", 9), ("singularity_array", 8),
            ("spy_probe", 9), ("tns_inquirer", 9), ("training_beacon", 5), ("credit_crystal", 5),
        ):
            spec = read_design(ROOT / f"art/{name}.json")
            folder = ROOT / "assets/studies" / name / spec["revision"]
            stats = verify_pair(folder, spec)
            self.assertTrue(all(level["batches"] == batches for level in stats.values()))
            self.assertEqual(png_size((folder / "review.png").read_bytes(), 4096), (3840, 2160))
            self.assertGreater((folder / "source.blend").stat().st_size, 0)

    def test_scenery_material_roles(self):
        for name in ("asteroid_ice", "asteroid_grey", "space_junk"):
            spec = read_design(ROOT / f"art/{name}.json")
            for level in ("near", "far"):
                path = ROOT / "assets/studies" / name / spec["revision"] / f"{level}.glb"
                doc, _ = unpack_glb(path.read_bytes())
                for mat in doc["materials"]:
                    with self.subTest(study=name, level=level, material=mat["name"]):
                        self.assertNotIn("emissiveTexture", mat)
                        if mat["name"] != "Glass":
                            pbr = mat["pbrMetallicRoughness"]
                            self.assertIn("baseColorTexture", pbr)
                            self.assertIn("metallicRoughnessTexture", pbr)

    def test_armour_and_scenery_maps(self):
        for name in (
            "bora_dagger",
            "hajod_fighter",
            "cassitor_drone",
            "star_patrol_capital",
            "nav_buoy", "cargo_crate", "asteroid_green", "asteroid_brown",
            "star_patrol_enforcer", "shuttle_medium", "luxury_liner", "merc_dart",
            "pirate_manta", "pirate_shrike", "pirate_demon", "merc_piranha",
            "bora_frigate", "bora_destroyer", "galspan_destroyer",
            "bora_carrier", "galspan_carrier",
            "bora_station", "galspan_station", "colony_station",
            "bora_miner", "galspan_miner", "science_vessel",
            "light_freighter", "void_pirate", "merc_corvus", "baronial_shuttle",
            "accelerator_ring",
            "cargo_medical",
            "credit_dropoff",
            "tunnel_asteroid",
            "mega_gate", "worker_drone", "comms_satellite",
            "gun_platform", "repair_platform", "laser_mine",
            "space_torpedo", "space_mine", "powerup_core",
            "medical_facility", "orbital_shipyard", "singularity_array",
            "spy_probe", "tns_inquirer", "training_beacon", "credit_crystal",
        ):
            spec = read_design(ROOT / f"art/{name}.json")
            folder = ROOT / "assets/studies" / name / spec["revision"]
            for level in ("near", "far"):
                doc, _ = unpack_glb((folder / f"{level}.glb").read_bytes())
                for mat in doc["materials"]:
                    pbr = mat["pbrMetallicRoughness"]
                    if name == "colony_station" and mat["name"] == "Asteroid Rock":
                        self.assertIn("baseColorTexture", pbr)
                        self.assertNotIn("metallicRoughnessTexture", pbr)
                        self.assertEqual(pbr["metallicFactor"], 0)
                        self.assertAlmostEqual(pbr["roughnessFactor"], 0.93)
                        continue
                    if "baseColorTexture" in pbr:
                        with self.subTest(asset=name, level=level, material=mat["name"]):
                            self.assertIn("metallicRoughnessTexture", pbr)
                            if spec["type"] == "asteroid":
                                self.assertNotIn("emissiveTexture", mat)
                                self.assertFalse(any(mat.get("emissiveFactor", [])))

    def reject(self, operation, reason=None):
        doc = copy.deepcopy(self.doc)
        blob = bytearray(self.blob)
        operation(doc, blob)
        with self.assertRaisesRegex(AssetError, "kite r01 far: " + (reason or ".+")):
            inspect_glb(glb(doc, blob), self.spec, self.level)

    def test_anchor_and_scene_damage(self):
        for edit in (
            lambda d, b: d["nodes"][0]["translation"].__setitem__(0, 0.02),
            lambda d, b: d["nodes"][0].update(name="rogue"),
            lambda d, b: d["nodes"][d["scenes"][0]["nodes"][0]]["children"].pop(),
            lambda d, b: d["nodes"][1].update(rotation=[0, 0, 0, 1]),
            lambda d, b: d["nodes"][0].update(children=[0]),
            lambda d, b: d["nodes"][0].update(name=d["nodes"][1]["name"]),
            lambda d, b: d.update(animations=[{}]),
            lambda d, b: d.update(extensionsRequired=["unexpected"]),
        ):
            self.reject(edit)

    def test_material_and_png_damage(self):
        def mat(d, key):
            return next(m for m in d["materials"] if m["name"] == key)

        def corrupt(d, b):
            start = d["bufferViews"][d["images"][0]["bufferView"]].get("byteOffset", 0)
            b[start + 30] ^= 1

        for edit in (
            lambda d, b: mat(d, "Glass").update(alphaMode="OPAQUE"),
            lambda d, b: mat(d, "Drive").pop("emissiveTexture"),
            lambda d, b: mat(d, "Signal").update(emissiveFactor=[0, 0, 0]),
            lambda d, b: mat(d, "Titanium")["pbrMetallicRoughness"].pop("metallicRoughnessTexture"),
            lambda d, b: d["images"][0].update(uri="external.png"),
            lambda d, b: d["textures"][0].update(source=-1),
            lambda d, b: d["buffers"][0].update(uri="external.bin"),
            corrupt,
        ):
            self.reject(edit)

    def test_invalid_indices_and_uv(self):
        def primitive(d):
            return d["meshes"][0]["primitives"][0]

        def change_first(d, b, attr, value):
            primitive_ref = primitive(d)
            idx = primitive_ref["attributes"][attr] if attr else primitive_ref["indices"]
            acc = d["accessors"][idx]
            start = d["bufferViews"][acc["bufferView"]].get("byteOffset", 0) + acc.get("byteOffset", 0)
            fmt = {5126: "<f", 5123: "<H", 5125: "<I"}[acc["componentType"]]
            struct.pack_into(fmt, b, start, value)

        for edit in (
            lambda d, b: change_first(d, b, "POSITION", float("nan")),
            lambda d, b: change_first(d, b, "NORMAL", 2.0),
            lambda d, b: change_first(d, b, "TEXCOORD_0", float("inf")),
            lambda d, b: change_first(d, b, None, 65535),
            lambda d, b: primitive(d)["attributes"].pop("TEXCOORD_0"),
            lambda d, b: primitive(d).update(indices=-1),
            lambda d, b: primitive(d).update(mode=1),
            lambda d, b: d["accessors"][0].update(count=9000000),
            lambda d, b: d["accessors"][0].update(byteOffset=2),
        ):
            self.reject(edit)

    def test_budgets_and_labels(self):
        for field, value in (("max_texture", 16), ("bounds_m", [0.1, 0.1, 0.1]), ("revision", "r02")):
            spec = {**self.spec, field: value}
            with self.assertRaises(AssetError):
                inspect_glb(glb(self.doc, self.blob), spec, self.level)
        with self.assertRaisesRegex(AssetError, "kite r01 far"):
            inspect_glb(b"not a glb", self.spec, self.level)
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "wrong.json"
            for change in (
                {"id": "../other"},
                {"required_materials": ["Titanium"]},
                {"type": "scenery-study", "required_materials": []},
                {"schema": 15},
                {"levels": []},
                {"units": "ft"},
                {"anchors": {"bad": [1]}},
            ):
                path.write_text(json.dumps(dict(self.spec, **change)), encoding="utf-8")
                with self.assertRaisesRegex(AssetError, "wrong.json"):
                    read_design(path)

    def test_decompression_budget(self):
        def chunk(kind, data):
            return (
                struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
            )

        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", 1, 1, 8, 2, 0, 0, 0))
        overrun = png + chunk(b"IDAT", zlib.compress(bytes(100000))) + chunk(b"IEND", b"")
        with self.assertRaisesRegex(AssetError, "scan lines"):
            png_size(overrun, 1024)

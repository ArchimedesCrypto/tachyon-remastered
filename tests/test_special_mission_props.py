from importlib.util import find_spec
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.glide import model, registry
from tools.studio import library, scrub

NAMES = ("malkar_sistine_chapel", "mars_billboard", "sol_shuttle_exile", "boo_special_object")
FILES = ("near.glb", "far.glb", "source.blend", "review.png")
HAS_PIL = find_spec("PIL")


class SpecialMissionProps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs = {name: library.specification(name) for name in NAMES}
        cls.audits = {name: library.audited(spec, library.BUNDLED) for name, spec in cls.specs.items()}

    def test_specs_and_exports_meet_the_study_contract(self):
        for name in NAMES:
            with self.subTest(name=name):
                spec, (folder, stats) = self.specs[name], self.audits[name]
                self.assertEqual(spec["revision"], "r01")
                self.assertEqual(sorted(p.name for p in folder.iterdir()), sorted(FILES))
                near, far = stats["near"], stats["far"]
                self.assertGreater(near["triangles"], 4 * far["triangles"])
                self.assertLessEqual(near["triangles"], 120000)
                self.assertLessEqual(far["triangles"], 9000)
                self.assertLessEqual(near["batches"], 12)
                self.assertEqual(near["batches"], far["batches"])

    def test_chapel_keeps_retail_scale_and_a_full_resolution_ceiling(self):
        stats = self.audits["malkar_sistine_chapel"][1]["near"]
        # Overall size of the mission object: 58.7 across, 52.4 high and 131.8 along.
        for low, high, size in zip(stats["minimum"], stats["maximum"], (58.67, 52.36, 131.84)):
            self.assertAlmostEqual(high - low, size, delta=1.0)
        fresco = [m for key, m in stats["textures"].items() if key.startswith("Fresco ")]
        self.assertEqual([(m["width"], m["height"]) for m in fresco], [(768, 1024)] * 8)
        self.assertEqual(len({m["sha256"] for m in fresco}), 8)

    @unittest.skipUnless(HAS_PIL, "Embedded maps need Pillow")
    def test_chapel_plaster_stays_matte_after_export(self):
        from io import BytesIO
        from PIL import Image
        from tools.probe import unpack_glb

        folder, _ = self.audits["malkar_sistine_chapel"]
        for level in ("near", "far"):
            doc, blob = unpack_glb((folder / f"{level}.glb").read_bytes())
            maps = [
                mat["pbrMetallicRoughness"]["metallicRoughnessTexture"]["index"]
                for mat in doc["materials"] if mat["name"].startswith("Fresco ")
            ]
            self.assertEqual(len(maps), 8)
            sources = {doc["textures"][index]["source"] for index in maps}
            self.assertEqual(len(sources), 1)
            image = doc["images"][sources.pop()]
            view = doc["bufferViews"][image["bufferView"]]
            start = view.get("byteOffset", 0)
            with Image.open(BytesIO(blob[start:start + view["byteLength"]])) as packed:
                low, high = packed.getchannel("G").getextrema()
                self.assertGreater(low, 160)
                self.assertGreater(high, low)
                self.assertEqual(packed.getchannel("B").getextrema(), (0, 0))

    def test_mars_keeps_a_complete_2048_pixel_plate(self):
        stats = self.audits["mars_billboard"][1]["near"]
        plates = [m for key, m in stats["textures"].items() if key.startswith("Mars ")]
        self.assertEqual([(m["width"], m["height"]) for m in plates], [(1024, 1024)] * 4)
        self.assertLessEqual(stats["maximum"][0] - stats["minimum"][0], 600)

    @unittest.skipUnless(HAS_PIL, "Embedded maps need Pillow")
    def test_shp1_packets_load_in_the_cpp_reader_at_full_resolution(self):
        from tests.test_renderer import HERE, compile_fixture

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reader = root / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            for name in NAMES:
                with self.subTest(name=name):
                    spec, (folder, stats) = self.specs[name], self.audits[name]
                    self.assertEqual(registry._reductions(name, stats), ())
                    packet = model.encode(spec, folder, stats)
                    self.assertLess(len(packet), model.MAX_PAYLOAD)
                    packet, _ = registry._fit_positions(packet, stats)
                    (root / "study.pack").write_bytes(packet)
                    run = subprocess.run([str(reader), "study.pack"], cwd=root, check=True,
                                         capture_output=True, text=True, timeout=30)
                    expected = (len(stats["near"]["textures"]), spec["levels"][0]["min_height_px"],
                                stats["near"]["triangles"], stats["far"]["triangles"])
                    self.assertEqual(tuple(map(int, run.stdout.split())), expected)

    @unittest.skipUnless(HAS_PIL, "Review plates need Pillow")
    def test_reviews_are_clean_4k_plates(self):
        from PIL import Image

        for name in NAMES:
            with self.subTest(name=name):
                path = self.audits[name][0] / "review.png"
                with Image.open(path) as image:
                    self.assertEqual((image.format, image.mode, image.size), ("PNG", "RGB", (3840, 2160)))
                    self.assertFalse(image.info)
                    image.load()
                    self.assertGreater(max(high - low for low, high in image.getextrema()), 200)
                data = path.read_bytes()
                self.assertEqual(scrub.strip_png_text(data), data)

    @unittest.skipUnless(find_spec("zstandard"), "Blender sources need zstandard")
    def test_every_product_is_free_of_private_and_retail_paths(self):
        sources = []
        for name in NAMES:
            folder = self.audits[name][0]
            for path in (library.ROOT / "art" / (name + ".json"), *(folder / f for f in FILES)):
                with self.subTest(path=path.name, name=name):
                    self.assertEqual(list(scrub.findings(path.relative_to(library.ROOT), scrub.contents(path))), [])
            sources.append(folder / "source.blend")
        try:
            from tools.probe import blender_path

            blender_path()
        except (OSError, ValueError, RuntimeError) as exc:
            self.skipTest(f"Blender unavailable: {exc}")
        self.assertEqual(scrub.blender(sources), [[] for _ in sources])


if __name__ == "__main__":
    unittest.main()

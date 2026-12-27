"""End-to-end checks for the five unregistered E09 flight studies."""

from importlib.util import find_spec
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_renderer import HERE, compile_fixture
from tools.glide import model, registry
from tools.studio import library, scrub, small_craft_extra
from tools.studio.contract import png_size


CRAFT = ("claw_fighter", "manta_fighter", "ripper_fighter", "valiant_fighter", "shuttle_small")


def bundled(name):
    spec = library.specification(name)
    return library.location(spec, library.BUNDLED)


class SmallCraftExtra(unittest.TestCase):
    @unittest.skipUnless(find_spec("PIL"), "Embedded maps need Pillow")
    def test_designs_and_lods(self):
        self.assertEqual(set(small_craft_extra.STUDIES), set(CRAFT))
        hashes = set()
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            reader = directory / ("shape.exe" if os.name == "nt" else "shape")
            with self.subTest(fixture="SHP1"):
                compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            for name in CRAFT:
                with self.subTest(name=name):
                    spec = library.specification(name)
                    self.assertEqual(spec["revision"], "r01")
                    self.assertEqual(spec["type"], "flight-study")
                    self.assertTrue({"bow", "pilot", "marker"} <= spec["anchors"].keys())
                    folder, stats = library.audited(spec, library.BUNDLED)
                    for row in stats.values():
                        self.assertLessEqual(row["batches"], 12)
                        self.assertNotIn(row["sha256"], hashes)
                        hashes.add(row["sha256"])
                    packet, _ = registry._fit_positions(model.encode(spec, folder, stats), stats)
                    self.assertLess(len(packet), 32 * 1024 * 1024)
                    self.assertEqual(packet[:4], b"SHP1")
                    if reader.is_file():
                        path = directory / "study.pack"
                        path.write_bytes(packet)
                        result = subprocess.check_output(
                            [reader, path.name], cwd=directory, timeout=30, text=True
                        )
                        self.assertEqual(
                            list(map(int, result.split())),
                            [
                                len(stats["near"]["textures"]),
                                spec["levels"][0]["min_height_px"],
                                stats["near"]["triangles"],
                                stats["far"]["triangles"],
                            ],
                        )

    @unittest.skipUnless(find_spec("PIL"), "Review plates need Pillow")
    def test_clean_rgb_reviews(self):
        from PIL import Image

        for name in CRAFT:
            with self.subTest(name=name):
                path = bundled(name) / "review.png"
                data = path.read_bytes()
                self.assertEqual(png_size(data, 4096), (3840, 2160))
                offset = 8
                while offset < len(data):
                    self.assertIn(data[offset + 4 : offset + 8], (b"IHDR", b"IDAT", b"IEND"))
                    offset += int.from_bytes(data[offset : offset + 4], "big") + 12
                with Image.open(path) as image:
                    self.assertEqual(image.mode, "RGB")
                    image.load()
                    self.assertFalse(image.info)
                    self.assertTrue(all(low < high for low, high in image.getextrema()))

    def test_no_private_paths(self):
        for name in CRAFT:
            folder = bundled(name)
            files = [library.ROOT / "art" / (name + ".json")]
            files.extend(
                folder / part for part in ("near.glb", "far.glb", "source.blend", "review.png")
            )
            for path in files:
                relative = path.relative_to(library.ROOT)
                with self.subTest(file=relative):
                    if path.suffix == ".blend" and not find_spec("zstandard"):
                        self.skipTest("Compressed Blender sources need zstandard")
                    data = scrub.contents(path)
                    if path.suffix == ".blend":
                        self.assertTrue(data.startswith(b"BLENDER"))
                    self.assertEqual(list(scrub.findings(relative, data)), [])

    def test_blender_dependencies(self):
        try:
            scrub.blender_path()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        sources = [bundled(name) / "source.blend" for name in CRAFT]
        self.assertEqual(scrub.blender(sources), [[] for _ in CRAFT])

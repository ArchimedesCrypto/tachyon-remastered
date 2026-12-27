"""Bundled industrial revisions, including the driver's real SHP1 reader."""

from pathlib import Path
import subprocess
import tempfile
import unittest
import zlib

from PIL import Image

from tests.test_renderer import HERE, compile_fixture
from tools.glide import model
from tools.studio import library, remaining_3d_kit, scrub

STUDIES = (
    "starbase_tower",
    "cassitor_station",
    "minelayer_vessel",
    "mission_core_crystal",
)
# tests.test_ocf_civilian_capitals covers the metre-scale rebuild of this one.
REBUILT = {"heavy_freighter"}


def folder(name):
    return library.ROOT / "assets" / "studies" / name / "r01"


class IndustrialStudies(unittest.TestCase):
    def test_designs_and_recipes(self):
        self.assertEqual(set(remaining_3d_kit.RECIPES), REBUILT.union(STUDIES))
        for name in STUDIES:
            with self.subTest(name=name):
                spec = library.specification(name)
                self.assertEqual(spec["revision"], "r01")
                for fine in (True, False):
                    kit = remaining_3d_kit.RECIPES[name].build(fine)
                    self.assertEqual(
                        {finish for _, finish, _ in kit.bodies},
                        set(spec["required_materials"]),
                    )

    def test_glbs_and_packets(self):
        for name in STUDIES:
            with self.subTest(name=name):
                spec = library.specification(name)
                directory, stats = library.audited(spec, library.BUNDLED)
                for row in stats.values():
                    self.assertTrue(1 <= row["batches"] <= 12)
                    self.assertGreaterEqual(min(row["minimum"]), -32)
                    self.assertLessEqual(max(row["maximum"]), 32)
                packet = model.encode(spec, directory, stats)
                self.assertLess(len(packet), 32 * 1024 * 1024)
                body = memoryview(packet)[model.HEADER.size :]
                self.assertEqual(model.HEADER.unpack_from(packet), (b"SHP1", len(body), zlib.crc32(body)))

    def test_driver_reader(self):
        with tempfile.TemporaryDirectory() as work:
            exe = Path(work) / "shape.exe"
            compile_fixture(HERE / "renderer" / "shape.cpp", exe)
            path = Path(work) / "study.shp"
            for name in STUDIES:
                with self.subTest(name=name):
                    spec = library.specification(name)
                    directory, stats = library.audited(spec, library.BUNDLED)
                    path.write_bytes(model.encode(spec, directory, stats))
                    result = subprocess.check_output([exe, path], timeout=30)
                    maps, threshold, near, far = map(int, result.split())
                    self.assertTrue(1 <= maps <= model.MAX_MAPS)
                    self.assertEqual(threshold, spec["levels"][0]["min_height_px"])
                    self.assertEqual((near, far), (stats["near"]["triangles"], stats["far"]["triangles"]))

    def test_reviews(self):
        for name in STUDIES:
            with self.subTest(name=name):
                with Image.open(folder(name) / "review.png", formats=["PNG"]) as image:
                    image.load()
                    self.assertEqual(image.size, (3840, 2160))
                    self.assertEqual(image.mode, "RGB")
                    self.assertFalse(image.info)

    def test_privacy(self):
        for name in STUDIES:
            paths = [library.ROOT / "art" / (name + ".json")]
            paths.extend(folder(name) / f for f in ("near.glb", "far.glb", "source.blend", "review.png"))
            for path in paths:
                relative = path.relative_to(library.ROOT)
                with self.subTest(path=relative):
                    self.assertEqual(list(scrub.findings(relative, scrub.contents(path))), [])

    def test_blender_dependencies(self):
        sources = [folder(name) / "source.blend" for name in STUDIES]
        self.assertEqual(scrub.blender(sources), [[] for _ in sources])

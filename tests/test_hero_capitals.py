"""E09 studies must load directly without a registry entry or a local selection."""

from pathlib import Path
import subprocess
import tempfile
import unittest
import zlib

from PIL import Image

from tests.test_renderer import HERE, compile_fixture
from tools.glide import model
from tools.studio import hero_capitals, library, scrub


# Rebuilt metre-scale hulls are covered by test_ocf_civilian_capitals and test_ocf_patrol_shuttles.
REBUILT = {"tycho_brahe", "deliverance", "bora_leviathan", "armon_patroli"}
NAMES = ("zeus_carrier",)


class HeroCapitals(unittest.TestCase):
    def test_recipes_and_exports(self):
        self.assertEqual(set(hero_capitals.STUDIES), REBUILT.union(NAMES))
        for name in NAMES:
            with self.subTest(study=name):
                spec = library.specification(name)
                self.assertEqual(spec["revision"], "r01")
                folder, stats = library.audited(spec, library.BUNDLED)
                for level in ("near", "far"):
                    kit = hero_capitals.STUDIES[name].build(level == "near")
                    triangles = sum(len(face) - 2 for part in kit.bodies.values() for face in part.faces)
                    self.assertEqual(triangles, stats[level]["triangles"])
                    self.assertEqual({m for _, m, _ in kit.bodies}, set(spec["required_materials"]))
                    self.assertLessEqual(stats[level]["batches"], 12)
                packet = model.encode(spec, folder, stats)
                self.assertLess(len(packet), 32 * 1024**2)
                payload = memoryview(packet)[model.HEADER.size :]
                self.assertEqual(
                    model.HEADER.unpack_from(packet), (b"SHP1", len(payload), zlib.crc32(payload))
                )

    def test_cpp_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "shape.exe"
            compile_fixture(HERE / "renderer" / "shape.cpp", exe)
            path = Path(tmp) / "ship.pack"
            for name in NAMES:
                with self.subTest(study=name):
                    spec = library.specification(name)
                    folder, stats = library.audited(spec, library.BUNDLED)
                    path.write_bytes(model.encode(spec, folder, stats))
                    output = subprocess.check_output([exe, path.name], cwd=tmp, timeout=30)
                    self.assertEqual(
                        list(map(int, output.split())),
                        [
                            len(stats["near"]["textures"]),
                            spec["levels"][0]["min_height_px"],
                            stats["near"]["triangles"],
                            stats["far"]["triangles"],
                        ],
                    )

    def test_reviews_and_privacy(self):
        for name in NAMES:
            with self.subTest(study=name):
                folder = library.location(library.specification(name), library.BUNDLED)
                with Image.open(folder / "review.png", formats=["PNG"]) as image:
                    image.load()
                    self.assertEqual(image.size, (3840, 2160))
                    self.assertEqual(image.mode, "RGB")
                    self.assertFalse(image.info)
                paths = [library.ROOT / "art" / (name + ".json")]
                paths.extend(folder / f for f in ("near.glb", "far.glb", "source.blend", "review.png"))
                for path in paths:
                    relative = path.relative_to(library.ROOT)
                    data = scrub.contents(path)
                    if path.suffix == ".blend":
                        self.assertTrue(data.startswith(b"BLENDER"))
                    self.assertEqual(list(scrub.findings(relative, data)), [], relative)

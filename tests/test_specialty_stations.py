"""Exercise the five bundled E10 studies without a game install or registry entry."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zlib

from PIL import Image

from tests.test_renderer import HERE, compile_fixture
from tools.glide import model
from tools.studio import library, scrub
from tools.studio.contract import png_size
from tools.studio.specialty_stations import RECIPES

NAMES = (
    "atlantic_casino",
    "redship_casino",
    "baron_hajod_station",
    "halley_research",
    "mad_pirate_station",
)


class SpecialtyStations(unittest.TestCase):
    def test_bundled_exports_and_packets(self):
        self.assertEqual(set(RECIPES), set(NAMES))
        for name in NAMES:
            with self.subTest(name=name):
                spec = library.specification(name)
                self.assertEqual((spec["type"], spec["revision"]), ("station", "r01"))
                folder, stats = library.audited(spec, library.BUNDLED)
                for level, limit in (("near", 120000), ("far", 9000)):
                    info = stats[level]
                    self.assertLessEqual(info["triangles"], limit)
                    self.assertLessEqual(info["batches"], 12)
                    self.assertEqual(set(spec["required_materials"]), set(info["materials"]))
                    self.assertGreaterEqual(min(info["minimum"]), -32)
                    self.assertLessEqual(max(info["maximum"]), 32)
                packet = model.encode(spec, folder, stats)
                magic, size, crc = model.HEADER.unpack_from(packet)
                payload = memoryview(packet)[model.HEADER.size :]
                self.assertLess(len(packet), 32 * 1024 * 1024)
                self.assertEqual((magic, size, crc), (b"SHP1", len(payload), zlib.crc32(payload)))

    def test_cpp_reader(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            exe = root / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", exe)
            for name in NAMES:
                with self.subTest(name=name):
                    spec = library.specification(name)
                    folder, stats = library.audited(spec, library.BUNDLED)
                    packet = root / "station.pack"
                    packet.write_bytes(model.encode(spec, folder, stats))
                    output = subprocess.check_output([exe, packet], cwd=root, timeout=30)
                    self.assertEqual(
                        list(map(int, output.split())),
                        [
                            len(stats["near"]["textures"]),
                            spec["levels"][0]["min_height_px"],
                            stats["near"]["triangles"],
                            stats["far"]["triangles"],
                        ],
                    )

    def test_clean_reviews_and_sources(self):
        blends = []
        for name in NAMES:
            with self.subTest(name=name):
                folder = library.location(library.specification(name), library.BUNDLED)
                self.assertEqual(
                    {p.name for p in folder.iterdir()},
                    {"source.blend", "near.glb", "far.glb", "review.png"},
                )
                for path in [library.ROOT / "art" / (name + ".json"), *folder.iterdir()]:
                    relative = path.relative_to(library.ROOT)
                    self.assertEqual(list(scrub.findings(relative, scrub.contents(path))), [], relative)
                blends.append(folder / "source.blend")
                path = folder / "review.png"
                data = path.read_bytes()
                self.assertEqual(png_size(data, 3840), (3840, 2160))
                with Image.open(path) as image:
                    self.assertEqual(image.mode, "RGB")
                    self.assertFalse(image.info)
                    image.verify()
                cursor = 8
                while cursor < len(data):
                    self.assertIn(data[cursor + 4 : cursor + 8], (b"IHDR", b"IDAT", b"IEND"))
                    cursor += 12 + int.from_bytes(data[cursor : cursor + 4], "big")
        self.assertEqual(scrub.blender(blends), [[] for _ in NAMES])

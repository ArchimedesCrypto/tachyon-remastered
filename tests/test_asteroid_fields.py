"""Offline checks for the ten field studies. Retail comparisons use the score command."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from PIL import Image

from tests.test_renderer import HERE, compile_fixture
from tools.glide import model
from tools.studio import asteroid_fields as fields, library, scrub


class AsteroidFields(unittest.TestCase):
    def test_designs(self):
        expected = {"asteroid_field_" + c: "ROID" + c.upper() + ".PAK" for c in "abefhikn"}
        expected.update(asteroid_ice_2="ICEROID2.PAK", asteroid_mover="MOVEROID.PAK")
        self.assertCountEqual(fields.NAMES, expected)
        for name, pak in expected.items():
            with self.subTest(name=name):
                spec = library.specification(name)
                self.assertEqual(spec["retail"]["pak"], pak)
                self.assertGreater(spec["retail"]["m_per_unit"], 0)
                geo = spec["geology"]
                self.assertIn(geo["stone"], fields.PALETTES)
                views = set() if name == "asteroid_mover" else set(fields.probe.VIEWS)
                if name == "asteroid_field_f":
                    views.add("bore")
                self.assertEqual(set(geo["profiles"]), views)

    def test_full_size_packets_in_cpp(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", exe)
            for name in fields.NAMES:
                with self.subTest(name=name):
                    spec = library.specification(name)
                    folder, stats = library.audited(spec, library.BUNDLED)
                    textures = stats["near"]["textures"]
                    self.assertCountEqual(
                        [(m["width"], m["height"]) for m in textures.values()],
                        [(1024, 1024)] * 2 + [(512, 512)] * 4,
                    )
                    packet = model.encode(spec, folder, stats, half_size_maps=())
                    self.assertLess(len(packet), 32 * 1024 * 1024)
                    path = root / "field.pack"
                    path.write_bytes(packet)
                    output = subprocess.check_output([exe, path], cwd=root, timeout=30)
                    self.assertEqual(
                        list(map(int, output.split())),
                        [
                            len(textures),
                            spec["levels"][0]["min_height_px"],
                            stats["near"]["triangles"],
                            stats["far"]["triangles"],
                        ],
                    )

    def test_sources_and_reviews(self):
        blends = []
        for name in fields.NAMES:
            with self.subTest(name=name):
                folder = library.location(library.specification(name), library.BUNDLED)
                self.assertEqual(
                    {p.name for p in folder.iterdir()},
                    {"source.blend", "near.glb", "far.glb", "review.png"},
                )
                for path in [library.ROOT / "art" / (name + ".json"), *folder.iterdir()]:
                    relative = path.relative_to(library.ROOT)
                    self.assertEqual(
                        list(scrub.findings(relative, scrub.contents(path))), [], relative
                    )
                blends.append(folder / "source.blend")
                review = folder / "review.png"
                data = review.read_bytes()
                self.assertEqual(scrub.strip_png_text(data), data)
                with Image.open(review) as image:
                    self.assertEqual(image.mode, "RGB")
                    self.assertEqual(image.size, (3840, 2160))
                    image.verify()
        self.assertEqual(scrub.blender(blends), [[] for _ in fields.NAMES])

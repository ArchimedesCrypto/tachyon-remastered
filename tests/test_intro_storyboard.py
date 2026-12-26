"""Offline checks of the original E15.3 storyboard exports."""

from importlib.util import find_spec
from pathlib import Path
import struct
import unittest

from tools.studio.contract import png_size

PACK = Path(__file__).resolve().parents[1] / "assets/studies/cinematics/r01"
SHOTS = (
    "shot01_gate_approach",
    "shot02_galspan_patrol",
    "shot03_bora_raiders",
    "shot04_dogfight_flash",
    "shot05_finale_horizon",
)


class StoryboardTests(unittest.TestCase):
    def test_rgb_plates_without_metadata(self):
        for name in SHOTS:
            for aspect, width in (("4x3", 2880), ("16x9", 3840)):
                with self.subTest(shot=name, aspect=aspect):
                    data = (PACK / f"{name}_{aspect}.png").read_bytes()
                    self.assertEqual(png_size(data, 3840), (width, 2160))
                    self.assertEqual(data[25], 2)
                    # Exclude even compressed text and EXIF carrying local paths.
                    offset = 8
                    while offset < len(data):
                        size, kind = struct.unpack_from(">I4s", data, offset)
                        self.assertIn(kind, (b"IHDR", b"IDAT", b"IEND"))
                        offset += size + 12

    @unittest.skipUnless(find_spec("PIL"), "Install Pillow to check plate pixels")
    def test_contrast_and_centered_projection(self):
        from PIL import Image, ImageChops, ImageStat

        for name in SHOTS:
            with (
                self.subTest(shot=name),
                Image.open(PACK / f"{name}_16x9.png") as wide,
                Image.open(PACK / f"{name}_4x3.png") as center,
            ):
                for image in (wide, center):
                    self.assertGreater(ImageStat.Stat(image.convert("L")).stddev[0], 8)
                crop = wide.crop((480, 0, 3360, 2160))
                self.assertIsNone(ImageChops.difference(crop, center).getbbox())

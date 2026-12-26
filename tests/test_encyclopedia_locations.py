"""Offline validation of the eight encyclopedia location pairs."""

from pathlib import Path
import unittest

from PIL import Image, ImageStat


PLATES = Path(__file__).resolve().parents[1] / "assets/studies/encyclopedia_locations/r01"
LOCATIONS = "agt bora brdisp gsdisp gspan hub myst vegas".split()


class EncyclopediaLocationTests(unittest.TestCase):
    def test_location_pairs(self):
        expected = {f"{prefix}_{name}.png" for name in LOCATIONS for prefix in "ab"}
        self.assertEqual({path.name for path in PLATES.glob("*.png")}, expected)

    def test_plates(self):
        for path in PLATES.glob("*.png"):
            with self.subTest(plate=path.name), Image.open(path) as plate:
                self.assertEqual(plate.format, "PNG")
                self.assertEqual(plate.mode, "RGB")
                self.assertEqual(plate.size, (512, 512))
                plate.load()
                self.assertFalse(plate.text, "Keep local paths and other text out of PNGs")
                # Exclude letterboxing so a flat scene cannot pass on margin contrast.
                scene = plate.crop((0, 96, 512, 416)).convert("L")
                self.assertGreater(ImageStat.Stat(scene).stddev[0], 8)

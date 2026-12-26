"""Full-frame Bora cockpit plates retain their registered 4:3 windows."""

from pathlib import Path
from unittest import TestCase

from PIL import Image, ImageChops


STUDIES = Path(__file__).resolve().parents[1] / "assets/studies"
SHIPS = ("cutlass", "battleaxe", "mace", "claymore", "warhammer")


def aperture(alpha):
    return alpha.point(lambda a: 255 if a < 128 else 0)


class WideBoraCabinTests(TestCase):
    def test_wide_plates(self):
        for ship in SHIPS:
            with self.subTest(ship=ship):
                cabin = STUDIES / ship / "r01/cabin"
                path = cabin / "wide/forward.png"
                self.assertTrue(path.is_file())
                with Image.open(path) as plate:
                    self.assertEqual(plate.format, "PNG")
                    self.assertEqual(plate.mode, "RGBA")
                    self.assertEqual(plate.size, (3840, 2160))
                    alpha = plate.getchannel("A")
                    self.assertFalse(plate.text, "Keep render metadata out of the PNG")
                with Image.open(cabin / "forward.png") as reference:
                    original = aperture(reference.getchannel("A"))
                center = aperture(alpha.crop((480, 0, 3360, 2160)))
                intersection = ImageChops.darker(center, original).histogram()[255]
                union = ImageChops.lighter(center, original).histogram()[255]
                self.assertGreaterEqual(intersection / union, 0.95)
                self.assertEqual(alpha.getpixel((1920, 1080)), 0)
                for x in (0, 3360):
                    wing = alpha.crop((x, 0, x + 480, 2160))
                    self.assertGreater(
                        wing.histogram()[255], wing.width * wing.height // 10
                    )
                    # The sill must reach the bottom of each wing without gaps.
                    self.assertEqual(
                        wing.crop((0, 2159, 480, 2160)).getextrema(), (255, 255)
                    )

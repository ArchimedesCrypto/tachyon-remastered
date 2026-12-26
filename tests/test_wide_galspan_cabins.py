"""Registration, side framing and distribution checks for the wide GalSpan plates."""

from pathlib import Path
from unittest import TestCase

from PIL import Image, ImageChops


STUDIES = Path(__file__).resolve().parents[1] / "assets/studies"
# Solid areas measured inwards from either outer edge. The Pegasus hood
# ends above the deck, while the Archangel hoop meets the console below.
FRAMES = {
    "poseidon": ((0, 0, 120, 180), (0, 2010, 120, 2160)),
    "pegasus": ((0, 0, 200, 900), (0, 1200, 60, 1500)),
    "phoenix": ((0, 0, 300, 270), (0, 1900, 300, 2160)),
    "archangel": ((180, 1170, 360, 1560), (0, 1790, 480, 2160)),
}


class WideGalSpanCabinTests(TestCase):
    def test_forward_plates(self):
        for ship, frames in FRAMES.items():
            folder = STUDIES / ship / "r01/cabin"
            path = folder / "wide/forward.png"
            with self.subTest(ship=ship):
                self.assertTrue(path.is_file())
                with Image.open(path) as plate:
                    self.assertEqual((plate.format, plate.mode, plate.size), ("PNG", "RGBA", (3840, 2160)))
                    alpha = plate.getchannel("A")
                    self.assertFalse(plate.text)
                self.assertEqual(alpha.getpixel((1920, 1080)), 0)
                with Image.open(folder / "forward.png") as original:
                    reference = original.getchannel("A")
                center = alpha.crop((480, 0, 3360, 2160))
                # Compare clear glass, thresholding the antialiased edges at half opacity.
                a, b = (mask.point(lambda value: 255 if value < 128 else 0) for mask in (reference, center))
                intersection = ImageChops.darker(a, b).histogram()[255]
                union = ImageChops.lighter(a, b).histogram()[255]
                self.assertGreaterEqual(intersection / union, 0.95)

                left = alpha.crop((0, 0, 480, 2160))
                right = alpha.crop((3360, 0, 3840, 2160)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                for side, wing in (("left", left), ("right", right)):
                    with self.subTest(side=side):
                        counts = wing.histogram()
                        self.assertGreater(counts[255], 0.10 * 480 * 2160)
                        self.assertGreater(counts[0], 0.10 * 480 * 2160)
                        for box in frames:
                            self.assertEqual(wing.crop(box).getextrema(), (255, 255), box)

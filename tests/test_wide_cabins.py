"""Check the 16:9 Kite 07 and Sable 18 cabin plates against their 4:3 originals."""

import importlib.util
from pathlib import Path
import re
import struct
from unittest import TestCase, skipUnless

ROOT = Path(__file__).resolve().parents[1]
CABINS = {
    "Kite 07": ROOT / "assets/studies/cabin/r01",
    "Sable 18": ROOT / "assets/studies/sable/r01/cabin",
}
SIZE = (3840, 2160)
TOP, BOTTOM = 216, 1404
LEFT, RIGHT = 480, 3360


def chunks(path):
    """Yield every PNG chunk except the compressed picture."""
    data = path.read_bytes()
    at = 8
    while at < len(data):
        (size,), kind = struct.unpack_from(">I", data, at), data[at + 4 : at + 8]
        if kind != b"IDAT":
            yield kind, data[at + 8 : at + 8 + size]
        at += 12 + size


class WideCabinMetadataTests(TestCase):
    def test_plates_carry_no_user_path(self):
        for name, folder in CABINS.items():
            with self.subTest(name):
                self.assertTrue((folder / "wide/source.blend").is_file())
                path = folder / "wide/forward.png"
                self.assertEqual(path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
                for kind, payload in chunks(path):
                    self.assertNotIn(kind, (b"zTXt", b"iTXt", b"eXIf"))
                    self.assertIsNone(
                        re.search(rb"[A-Za-z]:[\\/]|\\|/(?:home|users|mnt|tmp)/|\.local", payload, re.I), kind
                    )


@skipUnless(importlib.util.find_spec("PIL"), "Install Pillow to check the wide cabin renders")
class WideCabinTests(TestCase):
    @classmethod
    def setUpClass(cls):
        from PIL import Image

        cls.pairs = {}
        for name, folder in CABINS.items():
            pair = []
            for path in (folder / "wide/forward.png", folder / "forward.png"):
                with Image.open(path) as image:
                    image.load()
                    pair.append(image)
            cls.pairs[name] = pair

    def test_exact_size_and_mode(self):
        for name, (wide, old) in self.pairs.items():
            with self.subTest(name):
                self.assertEqual((wide.size, wide.mode), (SIZE, "RGBA"))
                self.assertEqual((old.size, old.mode), ((RIGHT - LEFT, SIZE[1]), "RGBA"))

    def test_flight_window_is_clear_across_the_full_width(self):
        for name, (wide, _) in self.pairs.items():
            with self.subTest(name):
                middle = wide.crop((0, TOP, SIZE[0], BOTTOM)).getchannel("A")
                self.assertEqual(middle.getextrema(), (0, 0))

    def test_side_wings_have_solid_roof_and_deck(self):
        for name, (wide, _) in self.pairs.items():
            with self.subTest(name):
                alpha = wide.getchannel("A")
                for left, right in ((0, LEFT), (RIGHT, SIZE[0])):
                    for top, bottom in ((0, TOP), (BOTTOM, SIZE[1])):
                        part = alpha.crop((left, top, right, bottom))
                        solid = part.histogram()[255] / (part.width * part.height)
                        self.assertGreater(solid, 0.35, (left, top))
                    # The deck reaches the picture's lower edge without a hole.
                    self.assertEqual(alpha.crop((left, SIZE[1] - 1, right, SIZE[1])).getextrema(), (255, 255))
                    # Each wing holds modeled detail, not a flat fill.
                    colors = wide.crop((left, BOTTOM, right, SIZE[1])).convert("RGB").getcolors(1 << 20)
                    self.assertGreater(len(colors), 1000)

    def test_wing_silhouettes_have_no_enclosed_gaps(self):
        # In each column solid art runs from the top edge down, or from the deck
        # line to the bottom. A second transition would be a hole or loose part.
        for name, (wide, _) in self.pairs.items():
            with self.subTest(name):
                alpha = wide.getchannel("A").point(lambda value: 255 * (value > 127))
                for x in (*range(0, LEFT, 3), *range(RIGHT, SIZE[0], 3)):
                    roof = alpha.crop((x, 0, x + 1, TOP)).tobytes()
                    deck = alpha.crop((x, BOTTOM, x + 1, SIZE[1])).tobytes()
                    self.assertNotIn(b"\x00\xff", roof, x)
                    self.assertNotIn(b"\xff\x00", deck, x)

    def test_center_crop_matches_the_original_picture(self):
        from PIL import Image, ImageChops, ImageStat

        for name, (wide, old) in self.pairs.items():
            with self.subTest(name):
                center = wide.crop((LEFT, 0, RIGHT, SIZE[1]))
                # Edge samples may vary, but no edge moves by half a pixel.
                edges = ImageChops.difference(center.getchannel("A"), old.getchannel("A"))
                self.assertLess(edges.getextrema()[1], 64)
                solid = old.getchannel("A").point(lambda value: 255 * (value > 127))

                def error(shift):
                    shifted = Image.new("RGBA", center.size)
                    shifted.paste(center, (shift, 0))
                    change = ImageChops.difference(shifted.convert("RGB"), old.convert("RGB"))
                    return sum(ImageStat.Stat(change, solid).mean) / 3

                aligned = error(0)
                # Render noise and the light returned by the new wings stay small.
                self.assertLess(aligned, 2)
                for shift in (-1, 1):
                    self.assertLess(aligned, error(shift), shift)

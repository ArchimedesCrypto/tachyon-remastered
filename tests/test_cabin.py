"""Read the authored cabin and check pilot visibility on synthetic images."""

import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from zlib import crc32

from tools.glide import cabin


@skipUnless(importlib.util.find_spec("PIL"), "Install Pillow to check the cabin render")
class CabinTests(TestCase):
    def test_forward_render_has_two_clear_bands_and_correct_length(self):
        packet = cabin.pack()
        magic, w, h, above, below, check = cabin.HEADER.unpack_from(packet)
        self.assertEqual((magic, w, h, above, below), (b"CAB1", 2880, 2160, 216, 1404))
        self.assertEqual(len(packet), 24 + 4 * 2880 * 972)
        self.assertEqual(crc32(packet[24:]), check)
        self.assertTrue((cabin.SOURCE.parent / "source.blend").is_file())

    def test_courier_console_is_distinct_and_keeps_the_same_clear_window(self):
        packet = cabin.pack(cabin.SABLE)
        self.assertTrue((cabin.SABLE.parent / "source.blend").is_file())
        self.assertEqual(len(packet), 24 + 4 * 2880 * 972)
        self.assertEqual(crc32(packet[24:]), cabin.HEADER.unpack_from(packet)[-1])
        self.assertNotEqual(packet, cabin.pack())

    def test_invalid_study_never_occupies_the_flight_window(self):
        from PIL import Image

        with TemporaryDirectory() as directory:
            path = Path(directory) / "study.png"
            Image.new("RGBA", (640, 480)).save(path)
            with self.assertRaisesRegex(ValueError, "RGBA"):
                cabin.pack(path)
            plate = Image.new("RGBA", (2880, 2160))
            plate.putpixel((1440, 1080), (255, 0, 0, 1))
            plate.save(path)
            with self.assertRaisesRegex(ValueError, "window"):
                cabin.pack(path)
            plate.putpixel((1440, 1080), (255, 0, 0, 0))
            plate.save(path)
            with self.assertRaisesRegex(ValueError, "band"):
                cabin.pack(path)

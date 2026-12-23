from io import BytesIO
import unittest
from unittest.mock import Mock

from tachyon.archive import Region, image_size
from tools.lab.markers import PLATES, encode_row, indexed_pcx, plate, stage_plate


class MarkerTests(unittest.TestCase):
    def test_high_values_and_long_runs(self):
        self.assertEqual(encode_row(b"\x00\xbf\xc0\xff"), b"\x00\xbf\xc1\xc0\xc1\xff")
        self.assertEqual(encode_row([7] * 65), b"\xff\x07\xc2\x07")

    def test_valid_fixture_and_no_bleed_across_rows(self):
        for size in (128, 256):
            data = plate(size)
            region = Region(BytesIO(data), "marker", 0, len(data))
            self.assertEqual(image_size(region), (size, size))
            self.assertEqual(region.fields(65, "BHH"), (1, size, 1))
            self.assertEqual(data[-769], 12)
            pos = 128
            colors = set()
            for _ in range(size):
                remaining = size
                while remaining > 0:
                    code = data[pos]
                    pos += 1
                    if code >= 192:
                        count = code & 63
                        self.assertGreater(count, 0)
                        code = data[pos]
                        pos += 1
                    else:
                        count = 1
                    remaining -= count
                    colors.add(code)
                self.assertEqual(remaining, 0)
            self.assertEqual(pos, len(data) - 769)
            self.assertEqual(colors, {1, 2, 3, 4})

    def test_reject_malformed_buffers(self):
        for args in [(5, bytes(25), bytes(768)), (4, b"short", bytes(768)), (4, bytes(16), b"")]:
            with self.assertRaises(ValueError):
                indexed_pcx(*args)

    def test_marker_is_limited_to_known_lab_slots(self):
        desk = Mock()
        with self.assertRaises(ValueError):
            stage_plate(desk, "../profile.sav")
        desk.run.assert_not_called()
        with unittest.mock.patch("builtins.print"):
            stage_plate(desk, "loadout")
        args, kwargs = desk.run.call_args
        self.assertEqual(args[-2], PLATES["loadout"][0])
        self.assertEqual(kwargs["input_data"], plate(256))
        self.assertIn("set -C", args[2])
        self.assertIn("/tmp/flight-started", args[2])

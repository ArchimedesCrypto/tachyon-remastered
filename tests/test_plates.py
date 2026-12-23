from dataclasses import replace
from importlib.util import find_spec
import unittest
from unittest.mock import patch
import zlib

from tools.glide import plates
from tools.lab import session
from tools.lab import compare


class PlateTests(unittest.TestCase):
    def test_half_open_screen_rectangles(self):
        self.assertEqual(compare.area(plates.KITE, (640, 480)), (176, 50, 332, 289))
        self.assertEqual(compare.area(plates.KITE, (3840, 2160)), (1272, 225, 1974, 1301))
        with self.assertRaises(ValueError):
            compare.area(plates.KITE, (1920, 1080))
        with self.assertRaises(ValueError):
            compare.compare("test", "../other", "frame-b", "kite")

    def test_packed_layout_and_pixel_checksum(self):
        plate = replace(plates.KITE, size=(2, 1))
        rgba = b"\x01\x02\x03\x04\x05\x06\x07\x08"
        with patch.object(plates, "rgba", return_value=rgba):
            payload = plates.pack((plate,))
        self.assertEqual(plates.HEADER.unpack_from(payload), (b"PLT1", 1))
        self.assertEqual(plates.ENTRY.size, 40)
        self.assertEqual(
            plates.ENTRY.unpack_from(payload, 8),
            (1, plate.tag, 0, 256, 256, 11, 2, 3, 0, 176, 50, 156, 239, 2, 1, zlib.crc32(rgba)),
        )
        self.assertEqual(payload[48:], rgba)

    def test_no_unbounded_unknown_or_truncated_plates(self):
        plate = replace(plates.KITE, size=(1, 1))
        with patch.object(plates, "rgba", return_value=b"rgba"):
            for group in (
                (),
                (plate,) * 33,
                (plate, plate),
                (plate, replace(plate, slot=2)),
                (replace(plate, size=(4096, 4096)),),
                (replace(plate, size=(0, 2)),),
                (replace(plate, path="../../unrelated.png"),),
                (replace(plate, size=(1, 2)),),
            ):
                with self.assertRaises(ValueError):
                    plates.pack(group)

    @unittest.skipUnless(find_spec("PIL"), "Lab image transport needs Pillow")
    def test_bundled_study_decodes_at_actual_resolution(self):
        data = plates.pack(plates.STUDIES["kite"])
        self.assertEqual(len(data), 48 + 780 * 1195 * 4)
        self.assertEqual(plates.ENTRY.unpack_from(data, 8)[-1], zlib.crc32(data[48:]))
        self.assertEqual(min(data[51::4]), 0)
        self.assertEqual(max(data[51::4]), 255)

    @patch("tools.lab.session.local_docker", return_value=["docker"])
    def test_disabled_by_default_and_restricted_to_driver(self, _docker):
        desk = session.Desktop("case")
        with patch.object(desk, "run", return_value="Requested off") as run:
            for params in [{"survey": True}, {"study": "kite"}, {"study": "unrelated", "glide": True}]:
                with self.assertRaises(ValueError):
                    desk.start(**params)
            with self.assertRaises(ValueError):
                desk.artwork("off\nhelp")
            run.assert_not_called()
            self.assertEqual(desk.artwork("off"), "Requested off")
            self.assertEqual(run.call_args.args[-1], "off")

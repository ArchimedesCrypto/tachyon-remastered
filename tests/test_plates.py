from dataclasses import replace
from pathlib import Path
import tempfile
from importlib.util import find_spec
import unittest
from unittest.mock import patch
import zlib

from tools.glide import plates
from tools.lab import session
from tools.lab import compare


class PlateTests(unittest.TestCase):
    def test_enamel_table_selects_observed_pairs_only(self):
        kite, sable, *records, catalog, plan = plates.study("enamel")
        self.assertEqual((catalog, plan), plates.SHIPYARD)
        self.assertEqual(catalog.region, (30, 60, 98, 75))
        self.assertEqual(plan.region, (24, 165, 256, 256))
        for sheet in (catalog, plan):
            self.assertFalse(sheet.moves or sheet.surface or sheet.aliases)
            self.assertEqual(sheet.size, tuple(5 * d for d in sheet.region[2:]))
        self.assertEqual(sable, plates.SABLE)
        self.assertEqual(sable.region, (176, 50, 122, 240))
        self.assertEqual(sable.size, (610, 1200))
        self.assertEqual(kite, plates.KITE)
        self.assertEqual(len(records), 7)
        self.assertEqual(sum(1 + len(record.aliases) for record in records), 89)
        launch = [key for r in records for key in r.aliases if key[0] == 0xEB18788D1ED4C0AB]
        self.assertEqual(launch, [(0xEB18788D1ED4C0AB, p, 16, 16) for p in (0x4D118319, 0xA6E066FB)])
        self.assertEqual(plates.ALIAS.size, 20)
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "table.csv"
            for rows in [
                "unknown,1234567800123456,32,32,00112233",
                "ink,1234567800123456,33,32,00112233",
                "ink,bad,32,32,00112233",
                "ink,1234567800123456,32,32,invalid",
                "ink,1234567800123456,32,32,00112233\nrail,1234567800123456,32,32,00112233",
            ]:
                path.write_text("finish,material,width,height,palettes\n" + rows, encoding="ascii")
                with self.assertRaises(ValueError):
                    plates.bindings(path)

    @unittest.skipUnless(find_spec("PIL"), "Lab image transport needs Pillow")
    def test_enamel_aliases_share_opaque_uploads(self):
        group = plates.study("enamel")
        data = plates.pack(group)
        self.assertEqual(plates.HEADER.unpack_from(data), (b"PLT3", 11))
        size = 8 + sum(plates.ENTRY.size + 4 * p.size[0] * p.size[1] for p in group)
        self.assertEqual(int.from_bytes(data[size : size + 4], "little"), 82)
        self.assertEqual(len(data), size + 4 + 82 * 20)
        self.assertEqual(plates.ALIAS.unpack_from(data, size + 4), (group[2].slot, *group[2].aliases[0]))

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
        self.assertEqual(plates.HEADER.unpack_from(payload), (b"PLT2", 1))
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

    @unittest.skipUnless(find_spec("PIL"), "Lab image transport needs Pillow")
    def test_panels_mix_one_flat_study_with_three_opaque_surfaces(self):
        data = plates.pack(plates.STUDIES["panels"])
        self.assertEqual(plates.HEADER.unpack_from(data), (b"PLT2", 4))
        cursor = plates.HEADER.size
        for item in plates.STUDIES["panels"]:
            header = plates.ENTRY.unpack_from(data, cursor)
            self.assertEqual(header[0], item.slot)
            self.assertEqual(header[7], 1 if item.surface else 3)
            cursor += plates.ENTRY.size + 4 * item.size[0] * item.size[1]
        self.assertEqual(len(data), cursor)

    def test_surface_has_no_screen_rect_and_rejects_transparency(self):
        surface = replace(plates.PANELS[0], size=(1, 1))
        with patch.object(plates, "rgba", return_value=bytes([0, 0, 0, 100])):
            with self.assertRaisesRegex(ValueError, "opaque"):
                plates.pack((surface,))
            with self.assertRaisesRegex(ValueError, "binding"):
                plates.pack((replace(surface, moves=True),))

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

    @unittest.skipUnless(find_spec("PIL") and find_spec("numpy"), "Optional display analysis")
    def test_static_comparison_excludes_motion_in_both_states_and_uses_signed_channels(self):
        from PIL import Image

        with tempfile.TemporaryDirectory() as work:
            paths = []
            for i in range(6):
                img = Image.new("RGB", (640, 480))
                img.putpixel((1, 2), (40 if i in (0, 1, 4) else 41, 0, 0))
                img.putpixel((12, 7), (0, 0 if i in (0, 1, 4) else 245, 0))
                img.putpixel((22, 11), (0, 0, 245 if i == 3 else 0))
                img.putpixel((34, 33), (0, 0, 245 if i == 1 else 0))
                path = Path(work) / f"test-{i}.png"
                img.save(path)
                paths.append(path)
            self.assertEqual(
                compare.consistency(paths),
                dict(stable=307198, moving=2, changed=2, peak=245, beyond_two=1, bounds=[1, 2, 13, 8]),
            )
            with self.assertRaisesRegex(ValueError, "six-frame"):
                compare.consistency(paths[:-1])
            with self.assertRaisesRegex(ValueError, "label"):
                compare.compare_six("ctrl", "../test")

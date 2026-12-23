"""Validate room resolution, display alignment and independent failure."""

from contextlib import redirect_stdout
from importlib.util import find_spec
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch
from zlib import crc32

from tools.glide import rgb, rooms
from tools.lab import revisions
from tools.studio import concourse


class ConcourseTests(TestCase):
    def test_projection_inverts_the_blender_camera(self):
        # Every interactive monitor is centered on its own logical region.
        for u, v, depth in (
            (32, 228, 4.918),
            (91, 226, 4.918),
            (598, 369, 3.305),
            (508, 358, 3.305),
            (215, 313, 4.42),
            (304, 314, 4.294),
        ):
            x, d, z = concourse.point(u, v, depth)
            self.assertEqual(d, depth)
            self.assertAlmostEqual(320 + x * 464 / d, u)
            self.assertAlmostEqual(206 - (z - 2.55) * 464 / d, v)

    def test_scene_provides_all_nine_live_display_surfaces(self):
        kit = concourse.alpha()
        displays = [body for (_, finish, _), body in kit.bodies.items() if finish == "Screen"]
        self.assertTrue(displays)
        # Nine program-driven displays plus the fixed pressure gauge.
        self.assertEqual(sum(len(body.points) for body in displays), 10 * 8)


@skipUnless(find_spec("PIL"), "Install Pillow to check room renders")
class RoomPacketTests(TestCase):
    def test_production_packets_fit_in_the_transfer(self):
        for slot, (name, w, h) in rooms.ROOMS.items():
            with self.subTest(room=name):
                packet = rooms.pack(slot)
                key = rgb.HEADER.unpack_from(packet)
                self.assertEqual(key[:4], (b"BAY1", slot, 2880, 2160))
                self.assertEqual(len(packet), rgb.HEADER.size + 3 * w * h)
                self.assertEqual(crc32(memoryview(packet)[rgb.HEADER.size :]), key[4])
                self.assertLess(len(packet), revisions.MAX_COMPONENT)
                self.assertIn(f"LabRoom{slot}.pack", revisions.FILES)

    def test_missing_damaged_and_incompatible_files_fall_back(self):
        from PIL import Image

        with TemporaryDirectory() as temp, patch.object(rooms, "ROOT", Path(temp)):
            with redirect_stdout(StringIO()) as output:
                path = Path(temp) / "alpha.png"
                self.assertEqual(list(rooms.available()), [])
                path.write_bytes(b"incomplete")
                self.assertEqual(list(rooms.available()), [])
                Image.new("RGB", (1440, 1080)).save(path)
                self.assertEqual(list(rooms.available()), [])
                Image.new("RGBA", (2880, 2160)).save(path)
                self.assertEqual(list(rooms.available()), [])
            self.assertEqual(output.getvalue().count("Skipping room study alpha"), 4)


@skipUnless(find_spec("PIL") and find_spec("numpy"), "Install Pillow and NumPy to render star charts")
class ChartStudyTests(TestCase):
    def test_repeatable_chart_with_margin_for_live_labels(self):
        from tools.studio import atlas

        self.assertEqual(len(atlas.CLOUDS), 7)
        candidate = atlas.build(640)
        self.assertEqual(candidate.size, (640, 480))
        self.assertEqual(candidate.mode, "RGB")
        self.assertEqual(candidate.tobytes(), atlas.build(640).tobytes())
        self.assertEqual(candidate.getpixel((52, 420)), (5, 13, 23))
        for x, y, *_ in atlas.CLOUDS:
            box = candidate.crop((x - 55, y - 55, x + 55, y + 55))
            self.assertTrue(any(hi - lo > 85 for lo, hi in box.getextrema()))
        with self.assertRaises(ValueError):
            atlas.build(641)

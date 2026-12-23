"""The orbital studies must be independently addressable and optional."""

from contextlib import redirect_stdout
from importlib.util import find_spec
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch
from zlib import crc32

from tools.glide import worlds


@skipUnless(find_spec("PIL"), "Install Pillow to check orbital maps")
class OrbitalTests(TestCase):
    def test_independent_valid_packets(self):
        seen = set()
        signatures = set()
        for slot, packet in worlds.available():
            with self.subTest(slot=slot):
                magic, index, w, h, checksum = worlds.HEADER.unpack_from(packet)
                name, width, height = worlds.MAPS[slot]
                self.assertEqual((magic, index, w, h), (b"SKY1", slot, width, height))
                self.assertEqual(len(packet), 20 + 3 * w * h)
                self.assertEqual(crc32(memoryview(packet)[20:]), checksum)
                self.assertNotIn(checksum, signatures, name)
                self.assertNotIn(slot, seen)
                seen.add(slot)
                signatures.add(checksum)
        self.assertEqual(seen, set(range(1, 13)))
        self.assertEqual(worlds.MAPS[8], ("earth", 4096, 2048))
        self.assertEqual(worlds.MAPS[7], ("luna", 2048, 1024))

    def test_failed_surfaces_do_not_disable_an_unrelated_map(self):
        from PIL import Image

        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "giant.png").write_bytes(b"invalid")
            Image.new("RGB", (512, 256)).save(root / "ember.png")
            Image.new("RGBA", (1024, 512)).save(root / "ash.png")
            Image.new("RGB", (256, 128)).save(root / "rust.png")
            output = StringIO()
            with patch.object(worlds, "ROOT", root), redirect_stdout(output):
                self.assertEqual([index for index, _ in worlds.available()], [2])
            for name in ("giant", "ash", "rust", "violet", "veil"):
                self.assertIn("Skipping world study " + name, output.getvalue())


@skipUnless(find_spec("PIL") and find_spec("numpy"), "Install Pillow and NumPy to check procedural art")
class AtmosphereTests(TestCase):
    def test_noise_repeats_along_both_axes_after_offsets(self):
        import numpy as np
        from tools.studio.atmosphere import field

        u = np.array([0, 0.125, 0.9375, -0.0625, 1.5], dtype=np.float32)
        v = np.array([0.875, 0.625, -0.1875, 0.0625, -0.25], dtype=np.float32)
        samples = field(u, v, 11, 9, 700)
        self.assertGreater(float(np.ptp(samples)), 0.1)
        np.testing.assert_allclose(samples, field(u + 1, v - 2, 11, 9, 700), atol=1e-6)

    def test_rebuilds_are_deterministic_and_have_correct_aspect(self):
        from tools.studio.atmosphere import build

        for name in ("night", "violet", "veil", "ash", "giant", "ocean", "luna", "earth", "cobalt"):
            with self.subTest(name=name):
                surface = build(name, 256)
                self.assertEqual(
                    surface.size, (256, 256 if name in {"night", "violet", "veil", "cobalt"} else 128)
                )
                self.assertEqual(surface.mode, "RGB")
                self.assertEqual(surface.tobytes(), build(name, 256).tobytes())
                self.assertTrue(all(hi - lo > 60 for lo, hi in surface.getextrema()))
        with self.assertRaises(ValueError):
            build("ocean", 200)

    def test_earth_coastlines_have_the_expected_orientation(self):
        from tools.studio.terra import coastlines

        mask = coastlines(1024)
        self.assertEqual(mask.shape, (512, 1024))
        for lon, lat, expected in (
            (20, 20, 1),
            (-60, -7, 1),
            (136, -26, 1),
            (-140, 16, 0),
            (0, -38, 0),
            (48, -83, 1),
        ):
            with self.subTest(lon=lon, lat=lat):
                self.assertEqual(
                    mask[int((90 - lat) * 512 / 180), int((180 + lon) * 1024 / 360)], expected
                )
        with self.assertRaises(ValueError):
            coastlines(255)

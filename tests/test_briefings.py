"""Check the authored card packets without starting a renderer."""

from contextlib import redirect_stdout
from importlib.util import find_spec
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch
from zlib import crc32

from tools.glide import briefings, rgb, rooms, worlds
from tools.lab import revisions
from tools.studio import course


class CourseTests(TestCase):
    def test_distinct_emitting_parts(self):
        for lamp, kit in (
            ("Ice", course.checkpoint("Ice")),
            ("Amber", course.checkpoint("Amber", True)),
            ("Amber", course.mine()),
        ):
            self.assertTrue(any(m == lamp and body.points for (_, m, _), body in kit.bodies.items()))


@skipUnless(find_spec("PIL"), "Install Pillow to check the illustration packets")
class IllustrationTests(TestCase):
    def test_ids_sizes_and_checksums(self):
        records = dict(briefings.available())
        self.assertEqual(records.keys(), briefings.PICTURES.keys())
        for i, data in records.items():
            with self.subTest(slot=i):
                _, w, h = briefings.PICTURES[i]
                self.assertEqual((w, h), (768, 576) if i <= 9 else (1280, 805))
                self.assertEqual(len(data), 3 * w * h + rgb.HEADER.size)
                checksum = crc32(data[rgb.HEADER.size :])
                self.assertEqual(rgb.HEADER.unpack_from(data), (b"ART1", i, w, h, checksum))
                self.assertIn(f"LabBrief{i}.pack", revisions.FILES)
        raw = sum(
            rgb.HEADER.size + 3 * w * h
            for group in (worlds.MAPS, rooms.ROOMS, briefings.PICTURES)
            for _, w, h in group.values()
        )
        self.assertGreaterEqual(revisions.MAX_ARCHIVE, raw + 4 * revisions.MAX_COMPONENT)

    def test_startup_can_omit_a_broken_card_but_a_refresh_cannot(self):
        base = briefings.ROOT
        with TemporaryDirectory() as path, patch.object(briefings, "ROOT", Path(path)):
            for name, _, _ in briefings.PICTURES.values():
                file = name + ".png"
                (Path(path) / file).write_bytes(
                    b"damaged" if name == "hub" else (base / file).read_bytes()
                )
            with redirect_stdout(StringIO()) as errors:
                good = dict(briefings.available())
            self.assertIn("Skipping illustration hub", errors.getvalue())
            self.assertEqual(good.keys(), briefings.PICTURES.keys() - {1})
            with self.assertRaises((OSError, ValueError)):
                briefings.pack(1)

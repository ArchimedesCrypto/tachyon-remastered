"""Check the authored card packets without starting a renderer."""

from contextlib import redirect_stdout, redirect_stderr
from importlib.util import find_spec
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch
from zlib import crc32

from tools.glide import briefings, rgb, rooms, worlds
from tools.lab import revisions
from tools.studio import __main__ as studio, course


class CourseTests(TestCase):
    def test_distinct_emitting_parts(self):
        for lamp, kit in (
            ("Ice", course.checkpoint("Ice")),
            ("Amber", course.checkpoint("Amber", True)),
            ("Amber", course.mine()),
            ("White", course.checkpoint("White")),
            ("Ember", course.pod()),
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

    def test_studio_rebuilds_selected_pictures_in_separate_editable_folders(self):
        def render(script, params, log, **kwargs):
            name, png, width, height, samples, device = params
            self.assertEqual(script, "briefing.py")
            self.assertEqual(log, png.with_suffix(".log"))
            self.assertEqual((samples, device), (8, "CPU"))
            self.assertEqual((width, height), (768, 576) if name == "hospital" else (1280, 805))
            png.parent.relative_to(work)
            png.write_bytes((briefings.ROOT / png.name).read_bytes())
            png.with_suffix(".blend").touch()

        with TemporaryDirectory() as folder, redirect_stdout(StringIO()):
            work = Path(folder)
            with patch.object(studio, "ROOT", work), patch.object(studio, "blender", side_effect=render):
                for _ in range(2):
                    self.assertEqual(
                        studio.main(["briefings", "hospital", "rescue", "--samples", "8"]), 0
                    )
                self.assertEqual(len(list(work.rglob("*.blend"))), 4)
                with redirect_stderr(StringIO()):
                    self.assertEqual(studio.main(["briefings", "all", "rescue"]), 1)
                    self.assertEqual(studio.main(["briefings", "rescue", "rescue"]), 1)
                self.assertEqual(len(list(work.rglob("*.png"))), 4)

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

import io
import random
import struct
import unittest
import zlib

from tachyon.archive import FormatError, Region, directory
from tests.test_archive import pff, region
from tools.lab.layout import Layout, Change, Span, plate_layout
from tools.lab.markers import plate


def render_synthetic(base, layout, offset, length):
    return b"".join(
        span.data if span.source is None else base[span.source : span.source + span.size]
        for span in layout.spans(offset, length)
    )


def pcx_stub(side=256):
    return struct.pack("<4B4H", 10, 5, 1, 8, 0, 0, side - 1, side - 1) + b"fixture pixels stay in source"


class LayoutTests(unittest.TestCase):
    def test_ranges_match_synthetic_reference_across_boundaries_and_eof(self):
        base = bytes(range(19))
        changes = (Change(0, 2, b"abc"), Change(4, 0, b"new"), Change(7, 4, b"x"), Change(18, 1, b"!"))
        view = Layout(len(base), changes)
        expected = b"abc" + base[2:4] + b"new" + base[4:7] + b"x" + base[11:18] + b"!"
        self.assertEqual(view.size, len(expected))
        for offset in range(len(expected) + 3):
            for count in range(len(expected) + 3):
                self.assertEqual(
                    render_synthetic(base, view, offset, count), expected[offset : offset + count]
                )

    def test_identity_layout_and_bounds(self):
        view = Layout(10, ())
        self.assertEqual(list(view.spans(1, 99)), [Span(9, 1)])
        self.assertEqual(list(view.spans(10, 1)), [])
        for start, count in ((-1, 1), (0, -1)):
            with self.assertRaises(ValueError):
                list(view.spans(start, count))
        for changes in (
            (Change(3, 4, b"a"), Change(5, 1, b"b")),
            (Change(-1, 2, b"a"),),
            (Change(11, 0, b"a"),),
            (Change(9, 2, b"a"),),
            (Change(2, 1, b""),),
        ):
            with self.assertRaises(FormatError):
                Layout(10, changes)
        with self.assertRaises(FormatError):
            Layout(2**31 - 1, (Change(1, 0, b"a"),))

    def test_only_new_pixels_and_metadata_in_plan(self):
        original = pff(
            [(b"gameplay.job", b"contract"), (b"orion.pcx", pcx_stub()), (b"music.mp3", b"music")]
        )
        source = original + b"test footer!"
        view = plate_layout(region(source), "loadout")
        fixture = plate(256)
        self.assertEqual(view.size, len(source) + len(fixture))
        self.assertEqual(sum(len(c.data) for c in view.changes), len(fixture) + 16)
        data = render_synthetic(source, view, 0, view.size)
        self.assertTrue(data.endswith(b"test footer!"))
        (source_dir,) = struct.unpack_from("<I", source, 16)
        (table,) = struct.unpack_from("<I", data, 16)
        self.assertEqual(table, source_dir + len(fixture))
        self.assertEqual(data[20:source_dir], source[20:source_dir])
        self.assertEqual(data[table : table + 36], source[source_dir : source_dir + 36])
        self.assertEqual(data[table + 72 :], source[source_dir + 72 :])
        self.assertEqual(struct.unpack_from("<I", data, table + 36 + 32)[0], zlib.crc32(fixture))
        _, entries = directory(region(data))
        self.assertEqual(entries["ORION.PCX"].read(0, len(fixture)), fixture)
        self.assertEqual(entries["GAMEPLAY.JOB"].read(0, 8), b"contract")
        self.assertEqual(entries["MUSIC.MP3"].read(0, 5), b"music")
        rng = random.Random(32760)
        for _ in range(500):
            offset, length = rng.randrange(view.size + 100), rng.randrange(8192)
            self.assertEqual(
                render_synthetic(source, view, offset, length), data[offset : offset + length]
            )

    def test_planning_never_reads_body_data(self):
        class HeaderOnly(io.BytesIO):
            def read(self, count=-1):
                if count < 0 or self.tell() < boundary and self.tell() + count > 32:
                    raise AssertionError("Inspected a source payload")
                return super().read(count)

        base = pff([(b"orion.pcx", pcx_stub()), (b"music.mp3", b"unrelated")])
        (boundary,) = struct.unpack_from("<I", base, 16)
        plate_layout(Region(HeaderOnly(base), "fake", 0, len(base)), "loadout")

    def test_reject_wrong_reference_or_slot(self):
        for data, key in (
            (pff([(b"orion.pcx", pcx_stub())]), "scripts"),
            (pff([(b"other.pcx", pcx_stub())]), "loadout"),
            (pff([(b"orion.pcx", pcx_stub(128))]), "loadout"),
            (pff([(b"orion.pcx", pcx_stub())], 32), "loadout"),
        ):
            with self.assertRaises(FormatError):
                plate_layout(region(data), key)

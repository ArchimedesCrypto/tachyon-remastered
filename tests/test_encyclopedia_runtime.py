"""ENC1 integrity, complete key coverage and native x86 draw/readback."""

import os
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from zlib import crc32

from PIL import Image

from tests.streamed_runtime import check_draw
from tests.test_renderer import INCLUDE
from tools.glide import extension, encyclopedia_pack
from tools.glide.encyclopedia_pack import HEADER, ENTRY, ROOT, SLOTS


class EncyclopediaRuntimeTests(unittest.TestCase):
    def test_disjoint_keys(self):
        for name in ("encyclopedia_keys.h", "encyclopedia_plates.h", "encyclopedia_plates.cpp"):
            self.assertEqual(extension.SOURCES.count(name), 1)
        ledger = (INCLUDE.parents[1] / "docs/portraits-news-inventory.md").read_text("utf8")
        names = [name for row in ledger.splitlines() if row.startswith("| E14 reference pairs ")
                 for name in row.split("`")[1].split()]
        self.assertCountEqual(names, [name for name, _, _ in encyclopedia_pack.ROWS])
        for folder, slots in (("encyclopedia", SLOTS[:48]), ("encyclopedia_locations", SLOTS[48:])):
            self.assertCountEqual((ROOT / folder / "r01").glob("*.png"), [ROOT / path for path, _, _ in slots])
        for name, path, _ in encyclopedia_pack.ROWS:
            self.assertEqual(name[0].lower(), Path(path).stem[0])
        tags = {tag for _, tag, _ in SLOTS}
        self.assertEqual((len(SLOTS), len(tags)), (64, 64))
        existing = set()
        for path in INCLUDE.iterdir():
            if path.suffix in (".h", ".cpp") and path.name != "encyclopedia_keys.h":
                existing.update(int(tag, 16) for tag in re.findall(
                    r"0x([0-9a-f]+)ULL\b", path.read_text("utf8"), re.I))
        self.assertGreaterEqual(len(existing), 1262)
        self.assertFalse(tags & existing)

    def test_retail_keys(self):
        from tachyon.archive import Region, directory

        archive = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Tachyon The Fringe\TACHYON.PFF")
        if not archive.is_file():
            self.skipTest("Retail PFF unavailable")
        # Wireframes use the same indexed 256-square PCX to ARGB1555 conversion.
        from tools.studio.wireframes import draw_key

        with archive.open("rb") as stream:
            _, entries = directory(Region(stream, archive.name, 0, archive.stat().st_size))
            for stem, _, tag in encyclopedia_pack.ROWS:
                entry = entries[stem + ".PCX"]
                self.assertEqual(draw_key(entry.read(0, entry.size)), int(tag, 16), stem)

    def test_full_round_trip(self):
        packet = encyclopedia_pack.pack()
        self.assertEqual(len(packet), encyclopedia_pack.MAX_BYTES)
        magic, count, checksum = HEADER.unpack_from(packet)
        self.assertEqual((magic, count), (b"ENC1", 64))
        pos = HEADER.size + count * ENTRY.size
        table = packet[HEADER.size:pos]
        self.assertEqual(crc32(table), checksum)
        for i, (tag, slot, crc) in enumerate(ENTRY.iter_unpack(table), 1):
            path, expected, size = SLOTS[i - 1]
            self.assertEqual((slot, tag), (i, expected))
            with Image.open(ROOT / path) as image:
                self.assertEqual(image.size, size)
                pixels = image.convert("RGBA").tobytes()
            self.assertEqual(crc32(pixels), crc)
            self.assertEqual(packet[pos:pos+len(pixels)], pixels)
            pos += len(pixels)
        self.assertEqual(pos, len(packet))

    def test_sparse_and_invalid_art(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            self.assertEqual(encyclopedia_pack.pack(root), HEADER.pack(b"ENC1", 0, 0))
            path, tag, size = SLOTS[-1]
            (root / path).parent.mkdir(parents=True)
            shutil.copyfile(ROOT / path, root / path)
            packet = encyclopedia_pack.pack(root)
            self.assertEqual(ENTRY.unpack_from(packet, HEADER.size)[:2], (tag, 64))
            for mode, dims in (("L", size), ("RGBA", (128, 128))):
                Image.new(mode, dims).save(root / path)
                with self.assertRaises(ValueError):
                    encyclopedia_pack.pack(root)

    @unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
    def test_gl_draw_and_fallback(self):
        check_draw(self, encyclopedia_pack, "encyclopedia", b"ENC1", (1, 2, 49))

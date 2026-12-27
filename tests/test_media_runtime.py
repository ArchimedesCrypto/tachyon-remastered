"""MED1 inventory, serialization, retail keys and x86 WGL readback."""

from io import BytesIO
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
from tools.glide import extension, media_pack, portraits
from tools.glide.media_pack import HEADER, ENTRY, ROOT, SLOTS, FINA_CLEAR


class MediaRuntimeTests(unittest.TestCase):
    def test_inventory_and_disjoint_keys(self):
        headers = {"briefing_story_keys.h", "briefing_bora_keys.h", "briefing_galspan_keys.h",
                   "tns_news_keys.h", "jake_strip_keys.h"}
        for name in (*headers, "media_plates.h", "media_plates.cpp"):
            self.assertEqual(extension.SOURCES.count(name), 1)
        alias = ROOT / "briefings_galspan/r01/JOBGAL9T.png"
        self.assertEqual(SLOTS[30][0].stem, "JOBBOR9T")
        for folder, slots in (("briefings_story", SLOTS[:16]), ("briefings_bora", SLOTS[16:31]),
                              ("briefings_galspan", SLOTS[31:44]), ("tns_news", SLOTS[44:60])):
            expected = [ROOT / path for path, _, _ in slots]
            if folder == "briefings_galspan":
                expected.append(alias)
            self.assertCountEqual((ROOT / folder / "r01").glob("*.png"), expected)
        self.assertEqual(SLOTS[-1][0], Path("jake_strips/r01/tns_fina.png"))
        tags = {tag for _, tag, _ in SLOTS} | {FINA_CLEAR}
        self.assertEqual((len(SLOTS), len(tags)), (61, 62))
        existing = set()
        for path in INCLUDE.iterdir():
            if path.suffix in (".h", ".cpp") and path.name not in headers:
                existing.update(int(tag, 16) for tag in re.findall(
                    r"0x([0-9a-f]+)ULL\b", path.read_text("utf8"), re.I))
        self.assertGreaterEqual(len(existing), 1326)
        self.assertFalse(tags & existing)

    def test_retail_keys(self):
        from tachyon.archive import Region, directory

        archive = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Tachyon The Fringe\TACHYON.PFF")
        if not archive.is_file():
            self.skipTest("Retail PFF unavailable")
        from tools.studio import jake_strips, wireframes

        with archive.open("rb") as stream:
            _, entries = directory(Region(stream, archive.name, 0, archive.stat().st_size))
            for path, tag, size in SLOTS:
                stem = path.stem.upper()
                entry = entries[stem + ".PCX"]
                raw = entry.read(0, entry.size)
                if stem == "TNS_FINA":
                    with Image.open(BytesIO(raw)) as image:
                        self.assertEqual(jake_strips.draw_key(image), tag)
                        self.assertEqual(jake_strips.draw_key(image, True), FINA_CLEAR)
                elif size == media_pack.BRIEFING:
                    self.assertEqual(portraits.draw_key(raw), tag, stem)
                    if stem == "JOBBOR9T":
                        other = entries["JOBGAL9T.PCX"]
                        self.assertEqual(other.read(0, other.size), raw)
                else:
                    self.assertEqual(wireframes.draw_key(raw), tag, stem)

    def test_full_round_trip(self):
        packet = media_pack.pack()
        self.assertEqual(len(packet), media_pack.MAX_BYTES)
        self.assertLess(len(packet), 100_000_000)
        self.assertLess(8 * max(w*h*4 for _, _, (w, h) in SLOTS), 32 * 1024**2)
        magic, count, checksum = HEADER.unpack_from(packet)
        self.assertEqual((magic, count), (b"MED1", 61))
        pos = HEADER.size + count * ENTRY.size
        table = packet[HEADER.size:pos]
        self.assertEqual(crc32(table), checksum)
        for i, (tag, slot, crc) in enumerate(ENTRY.iter_unpack(table), 1):
            path, expected, size = SLOTS[i - 1]
            self.assertEqual((slot, tag), (i, expected))
            with Image.open(ROOT / path) as image:
                if i > 44:
                    self.assertEqual(image.size, (1024, 1024))
                    image = image.resize((512, 512), Image.Resampling.LANCZOS)
                self.assertEqual(image.size, size)
                pixels = image.convert("RGBA").tobytes()
            self.assertEqual(crc32(pixels), crc)
            self.assertEqual(packet[pos:pos+len(pixels)], pixels)
            pos += len(pixels)
        self.assertEqual(pos, len(packet))

    def test_sparse_and_invalid_art(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            self.assertEqual(media_pack.pack(root), HEADER.pack(b"MED1", 0, 0))
            path, tag, size = SLOTS[-1]
            (root / path).parent.mkdir(parents=True)
            shutil.copyfile(ROOT / path, root / path)
            self.assertEqual(ENTRY.unpack_from(media_pack.pack(root), HEADER.size)[:2], (tag, 61))
            for mode, dims in (("L", (1024, 1024)), ("RGB", size)):
                Image.new(mode, dims).save(root / path)
                with self.assertRaises(ValueError):
                    media_pack.pack(root)

    @unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
    def test_gl_draw_and_fallback(self):
        check_draw(self, media_pack, "media", b"MED1", (1, 2, 17, 32, 45, 61))

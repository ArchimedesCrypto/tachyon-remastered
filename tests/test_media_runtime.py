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


def visible_picture(path, image):
    if path.stem == "megagate":
        return image.crop((0, 0, 504, 376))
    if path.stem.upper().startswith(("NWS_", "TNS_")) or path.stem in (
        "dispstn", "dispute", "venuster", "marsrena"
    ):
        left, top = (8, 5) if path.stem == "NWS_SOLG" else (0, 0)
        return image.crop((4 * left, 4 * top, 1024, 4 * (top + 161)))
    return image


class MediaRuntimeTests(unittest.TestCase):
    def test_inventory_and_disjoint_keys(self):
        families = (
            ("briefings_story", 16), ("briefings_bora", 15), ("briefings_galspan", 13),
            ("tns_news", 16), ("jake_strips", 1), ("briefings_arena", 16),
            ("briefings_large", 16), ("tns_news_charts", 15), ("tns_news_fleet", 20),
            ("tns_news_extra_a", 17), ("tns_news_extra_b", 17),
            ("tns_news_bulletins", 16), ("tns_news_story", 16),
            ("briefings_small_a", 14), ("briefings_small_b", 16),
            ("briefings_large_a", 18), ("briefings_large_b", 17),
            ("briefings_large_c", 16), ("misc_2d", 15),
        )
        headers = {"jake_strip_keys.h"}
        start = 0
        for folder, count in families:
            paths = [path.as_posix() for path, _, _ in SLOTS[start:start+count]]
            start += count
            if folder == "jake_strips":
                self.assertEqual(paths, ["jake_strips/r01/tns_fina.png"])
                continue
            headers.add(folder.replace("briefings_", "briefing_") + "_keys.h")
            if folder == "briefings_galspan":
                paths.append("briefings_galspan/r01/JOBGAL9T.png")
            if folder == "briefings_small_a":
                paths.extend(("briefings_small_a/r01/jobfr26t.png", "briefings_small_a/r01/jobmys9t.png"))
            if folder == "briefings_large_c":
                paths.append("briefings_large_c/r01/jpc_i06.png")
            if folder == "misc_2d":
                paths.append("misc_2d/r01/cl1b.png")
            # Compare strings to check filename case even on Windows.
            files = (ROOT / folder / "r01").glob("*.png")
            self.assertCountEqual((p.relative_to(ROOT).as_posix() for p in files), paths)
        self.assertEqual(start, len(SLOTS))
        for name in (*headers, "media_plates.h", "media_plates.cpp"):
            self.assertEqual(extension.SOURCES.count(name), 1)
        self.assertEqual(SLOTS[30][0].stem, "JOBBOR9T")
        self.assertEqual(sum(path.stem.upper().startswith("NWS_") for path, _, _ in SLOTS), 117)
        tags = {tag for _, tag, _ in SLOTS} | {FINA_CLEAR}
        self.assertEqual((len(SLOTS), len(tags)), (290, 291))
        existing = set()
        for path in INCLUDE.iterdir():
            if path.suffix in (".h", ".cpp") and path.name not in headers:
                existing.update(int(tag, 16) for tag in re.findall(
                    r"0x([0-9a-f]+)ULL\b", path.read_text("utf8"), re.I))
        self.assertGreaterEqual(len(existing), 1326)
        self.assertFalse(tags & existing)

    def test_retail_keys(self):
        from tachyon.archive import Region, directory
        from tachyon.inventory import locate

        try:
            archive = locate() / "Tachyon.pff"
        except FileNotFoundError:
            self.skipTest("Retail PFF unavailable")
        from tools.studio import jake_strips, wireframes

        with archive.open("rb") as stream:
            _, entries = directory(Region(stream, archive.name, 0, archive.stat().st_size))
            aliases = {"JOBBOR9T": "JOBGAL9T", "JOBGAL8T": "JOBMYS9T",
                       "JOBDI09T": "JOBFR26T", "JOBI06": "JPC_I06"}
            for path, tag, size in SLOTS:
                stem = path.stem.upper()
                entry = entries[stem + ".PCX"]
                raw = entry.read(0, entry.size)
                if stem in aliases:
                    other = entries[aliases[stem] + ".PCX"]
                    self.assertEqual(other.read(0, other.size), raw)
                if stem == "TNS_FINA":
                    with Image.open(BytesIO(raw)) as image:
                        self.assertEqual(jake_strips.draw_key(image), tag)
                        self.assertEqual(jake_strips.draw_key(image, True), FINA_CLEAR)
                elif stem == "JOBG16":
                    # The retail loader decodes one plane and treats the tail as a palette.
                    from tests.test_briefings_large_b import menu_indices
                    self.assertEqual(raw[65], 3)
                    self.assertEqual(jake_strips.draw_key(menu_indices(raw), True), tag)
                elif stem.startswith("MP_PRV"):
                    with Image.open(BytesIO(raw)) as image:
                        self.assertEqual(image.size, (159, 112))
                        upload = image.crop((0, 0, 256, 128))
                        self.assertEqual(jake_strips.draw_key(upload, True), tag)
                elif size in (media_pack.BRIEFING, media_pack.GATE):
                    self.assertEqual(portraits.draw_key(raw), tag, stem)
                else:
                    self.assertEqual(wireframes.draw_key(raw), tag, stem)

    def test_full_round_trip(self):
        packet = media_pack.pack()
        self.assertEqual(len(packet), media_pack.MAX_BYTES)
        self.assertLess(len(packet), 368_000_000)
        self.assertLess(8 * max(w*h*4 for _, _, (w, h) in SLOTS), 16 * 1024**2)
        magic, count, checksum = HEADER.unpack_from(packet)
        self.assertEqual((magic, count), (b"MED1", 290))
        pos = HEADER.size + count * ENTRY.size
        table = packet[HEADER.size:pos]
        self.assertEqual(crc32(table), checksum)
        for i, (tag, slot, crc) in enumerate(ENTRY.iter_unpack(table), 1):
            path, expected, size = SLOTS[i - 1]
            self.assertEqual((slot, tag), (i, expected))
            with Image.open(ROOT / path) as image:
                if 78 <= i <= 93 or 225 <= i <= 275:
                    self.assertEqual(image.size, (1280, 805))
                    image = image.resize((636, 400), Image.Resampling.LANCZOS)
                elif i == 288:
                    self.assertEqual(image.size, (512, 512))
                    image = visible_picture(path, image)
                elif 94 <= i <= 194 or 45 <= i <= 61 or i >= 286:
                    self.assertEqual(image.size, (1024, 1024))
                    image = visible_picture(path, image).resize((512, 512), Image.Resampling.LANCZOS)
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
            self.assertEqual(ENTRY.unpack_from(media_pack.pack(root), HEADER.size)[:2], (tag, 290))
            for mode, dims in (("L", (1024, 1024)), ("RGB", size)):
                Image.new(mode, dims).save(root / path)
                with self.assertRaises(ValueError):
                    media_pack.pack(root)

    @unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
    def test_gl_draw_and_fallback(self):
        check_draw(self, media_pack, "media", b"MED1",
                   (1, 2, 17, 32, 45, 61, 62, 78, 94, 109, 129, 146, 163, 179,
                    195, 209, 225, 244, 260, 276, 286, 288, 289, 290),
                   visible=visible_picture)

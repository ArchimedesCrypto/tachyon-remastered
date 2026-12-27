"""Offline checks for the sixteen Batch B small cards and their level-zero draw tags."""

from hashlib import sha256
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tachyon.archive import Region, directory
from tachyon.inventory import locate
from tools.glide.portraits import draw_key
from tools.studio import scrub


ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "assets/studies/briefings_small_b/r01"
GLIDE = ROOT / "tools/glide"

# Keep the archive-derived associations stable even if two header rows are swapped.
EXPECTED = {
    "JOBNE24T": 0x0FA9B78BD9FB2395,
    "JOBNE25T": 0x9A6429D52E6F4E2E,
    "JOBNE26T": 0xD22727700C866D12,
    "JPC_G17": 0x4F2DD39DBB3E5CEA,
    "JPC_I11": 0x584CC5F4BC2EF60D,
    "JPC_MALT": 0x662E790B231F4B23,
    "JPC_RORY": 0xE8BFAA685C600821,
    "JPICBASE": 0x2731FD1272DA95E6,
    "JPICBORA": 0x51CC2EAC093C9D6E,
    "JPICTRING": 0x369FDB630CDA6DE7,
    "JPICTRNG": 0x54A46B22D4C5F9BB,
    "JPIC_HAJ": 0xDC098F6523C85864,
    "JPIC_LAK": 0xDA9E41BAEB3A0E20,
    "JPIC_LOR": 0xB5D7B44F434218A4,
    "JPIC_MAL": 0x9FE98B36D1ABA97C,
    "JPIC_ONR": 0x72179637A3BB6A93,
}


class SmallBriefingsB(unittest.TestCase):
    def test_plates(self):
        paths = sorted(PLATES.glob("*.png"))
        self.assertEqual(
            {p.name for p in paths}, {stem.lower() + ".png" for stem in EXPECTED}
        )
        pixels = set()
        for path in paths:
            with self.subTest(plate=path.name), Image.open(path, formats=["PNG"]) as im:
                self.assertEqual(im.size, (768, 576))
                self.assertEqual(im.mode, "RGB")
                self.assertFalse(im.is_animated)
                self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 5)
                pixels.add(sha256(im.tobytes()).digest())
        self.assertEqual(len(pixels), 16)

    def test_draw_keys(self):
        header = (GLIDE / "briefing_small_b_keys.h").read_text(encoding="utf-8")
        rows = re.findall(r"0x([0-9a-fA-F]{16})ULL,\s*// (\w+)", header)
        self.assertEqual(len(rows), 16)
        self.assertEqual(
            [(name, int(tag, 16)) for tag, name in rows], list(EXPECTED.items())
        )
        tags = [int(value, 16) for value in re.findall(r"0x[0-9a-fA-F]+", header)]
        self.assertEqual(len(tags), 16)
        self.assertEqual(len(set(tags)), 16)
        self.assertNotIn(0, tags)
        for path in [GLIDE / "job_board.h", *GLIDE.glob("briefing_*_keys.h")]:
            if path.name == "briefing_small_b_keys.h":
                continue
            with self.subTest(header=path.name):
                values = re.findall(r"0x[0-9a-fA-F]+", path.read_text(encoding="utf-8"))
                self.assertTrue(values)
                self.assertFalse(
                    set(tags).intersection(int(value, 16) for value in values)
                )

    def test_retail_keys(self):
        try:
            archive = locate() / "TACHYON.PFF"
            stream = archive.open("rb")
        except FileNotFoundError:
            self.skipTest("Retail archive unavailable")
        with stream:
            _, entries = directory(
                Region(stream, archive.name, 0, archive.stat().st_size)
            )
            for stem, expected in EXPECTED.items():
                with self.subTest(stem=stem):
                    entry = entries[stem + ".PCX"]
                    self.assertEqual(draw_key(entry.read(0, entry.size)), expected)

    def test_clean_files(self):
        for path in [
            ROOT / "tools/studio/briefings_small_b.py",
            GLIDE / "briefing_small_b_keys.h",
            Path(__file__).resolve(),
            *PLATES.glob("*.png"),
        ]:
            with self.subTest(file=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertTrue(
                        scrub.strip_png_text(data) == data, "PNG text metadata"
                    )

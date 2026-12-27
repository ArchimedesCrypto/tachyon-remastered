"""Offline checks for the eighteen large cards and their level-zero draw tags."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import scrub


ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "assets/studies/briefings_large_a/r01"
GLIDE = ROOT / "tools/glide"

# Keep the archive-derived associations stable even if two header rows are swapped.
EXPECTED = {
    "JOBB09": 0x264941C2F92A5298,
    "JOBBC03B": 0xB2923A526E664567,
    "JOBBC03C": 0x063FADB10A795AE0,
    "JOBBC03D": 0x5B19CD56F14AE797,
    "JOBBC07": 0x6B84CC39F8CCBAEB,
    "JOBBOR07": 0x2F6C1106F1DE45C2,
    "JOBBOR08": 0x40CC5C997A113A4B,
    "JOBBOR09": 0x1C37B176ED696E17,
    "JOBCASS": 0x12EB019E3C8D9F2B,
    "JOBCASSB": 0x997EE8DC63FEA3EF,
    "JOBCNGRT": 0xD5226E2AC1A1EF69,
    "JOBDIS08": 0x2712B79B5016ED05,
    "JOBDIS09": 0xB95F03110DFED241,
    "JOBDIS10": 0xAA1044B8F7E9ACF3,
    "JOBFOG": 0x7D10ED2F94A08964,
    "JOBFRN24": 0x01B52A01C1C6B0B7,
    "JOBFRN25": 0xBEC72D8527590CB4,
    "JOBFRN26": 0x53BD137BFADA1599,
}


class LargeBriefingsA(unittest.TestCase):
    def test_plates(self):
        paths = sorted(PLATES.glob("*.png"))
        self.assertEqual(
            {p.name for p in paths}, {stem.lower() + ".png" for stem in EXPECTED}
        )
        pixels = set()
        for path in paths:
            with self.subTest(plate=path.name), Image.open(path, formats=["PNG"]) as im:
                self.assertEqual(im.size, (1280, 805))
                self.assertEqual(im.mode, "RGB")
                self.assertFalse(im.is_animated)
                self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 5)
                pixels.add(sha256(im.tobytes()).digest())
        self.assertEqual(len(pixels), len(EXPECTED))

    def test_draw_keys(self):
        header = (GLIDE / "briefing_large_a_keys.h").read_text(encoding="utf-8")
        rows = re.findall(r"0x([0-9a-fA-F]{16})ULL,\s*// (\w+)", header)
        self.assertEqual(len(rows), len(EXPECTED))
        self.assertEqual({name: int(tag, 16) for tag, name in rows}, EXPECTED)
        tags = [int(value, 16) for value in re.findall(r"0x[0-9a-fA-F]+", header)]
        self.assertEqual(len(tags), len(EXPECTED))
        self.assertEqual(len(set(tags)), len(EXPECTED))
        self.assertNotIn(0, tags)
        self.assertEqual([name for tag, name in rows], list(EXPECTED))
        for path in [GLIDE / "job_board.h", *GLIDE.glob("briefing*keys.h")]:
            if path.name == "briefing_large_a_keys.h":
                continue
            with self.subTest(header=path.name):
                contents = path.read_text(encoding="utf-8")
                existing = {
                    int(v, 16) for v in re.findall(r"0[xX][0-9a-fA-F]+", contents)
                }
                self.assertFalse(existing.intersection(tags))

    def test_retail(self):
        from tachyon.archive import Region, directory
        from tachyon.inventory import locate
        from tools.studio.tns_news_plates import draw_key

        try:
            archive = locate() / "TACHYON.PFF"
        except FileNotFoundError:
            self.skipTest("Retail installation unavailable")
        if not archive.is_file():
            self.skipTest("Retail archive unavailable")
        with archive.open("rb") as stream:
            entries = directory(
                Region(stream, archive.name, 0, archive.stat().st_size)
            )[1]

            def read(stem):
                entry = entries[stem + ".PCX"]
                return entry.read(0, entry.size)

            for stem, key in EXPECTED.items():
                raw = read(stem)
                with self.subTest(stem=stem), Image.open(BytesIO(raw)) as image:
                    self.assertEqual(draw_key(image), key)
                    identical = {
                        name
                        for name, entry in entries.items()
                        if entry.size == len(raw) and entry.read(0, entry.size) == raw
                    }
                    self.assertEqual(identical, {stem + ".PCX"})

            # The thumbnail pair aliases, but the two wide route uploads are distinct.
            with Image.open(BytesIO(read("JOBGAL09"))) as image:
                self.assertNotEqual(draw_key(image), EXPECTED["JOBBOR09"])

    def test_clean_files(self):
        for path in [
            ROOT / "tools/studio/briefings_large_a.py",
            GLIDE / "briefing_large_a_keys.h",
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

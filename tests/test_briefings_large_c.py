"""Wide batch C Job Board plates, pinned upload order and optional retail verification."""

from hashlib import sha256
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tachyon.archive import Region, directory
from tachyon.inventory import locate
from tools.studio.wireframes import draw_key
from tools.studio import scrub

ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "assets/studies/briefings_large_c/r01"
GLIDE = ROOT / "tools/glide"
HEADER = GLIDE / "briefing_large_c_keys.h"
EXPECTED = {
    "JOBI40A": 0x81C2B3BFD8844F1B,
    "JOBI40B": 0x7618A468C88443A3,
    "JOBI41": 0xA6F340E9CDA11D3F,
    "JOBMYS08": 0x8649556C9BF87811,
    "JOBMYS09": 0xBFFCE02D3C45AF14,
    "JOBNEU24": 0xCB7E49B6D6A369FA,
    "JOBNEU25": 0x8F57A8EDFF86F501,
    "JOBNEU26": 0xD97ADF9090FA42ED,
    "JOBSING": 0xE905129167B55A08,
    "JOBSING2": 0x0A9F30AAB5EF4AF1,
    "JOBSING3": 0x0597713D290A5354,
    "JOBWING": 0x0C2B277E20914798,
    "JOB_GAIA": 0x44ABE94AA8BF6FAD,
    "JOB_VOID": 0xE323938CD51EF1DA,
    "JPC_I06": 0xE9113B1C6E275459,
    "JPC_LAK1": 0xDC5A717D91642563,
    "JPICHAL2": 0x1DEF87B82F3DF1F7,
}
ALIASES = {"JPC_I06": "JOBI06"}


class LargeBriefingsC(unittest.TestCase):
    def test_plates(self):
        paths = sorted(PLATES.glob("*.png"))
        self.assertEqual(
            [p.name for p in paths], sorted(n.lower() + ".png" for n in EXPECTED)
        )
        pixels = set()
        for path in paths:
            with self.subTest(plate=path.name), Image.open(path, formats=["PNG"]) as im:
                self.assertEqual(im.size, (1280, 805))
                self.assertEqual(im.mode, "RGB")
                self.assertFalse(im.is_animated)
                self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 5)
                pixels.add(sha256(im.tobytes()).digest())
                self.assertFalse(im.info)
                data = path.read_bytes()
                self.assertTrue(scrub.strip_png_text(data) == data, "PNG text metadata")
        self.assertEqual(len(pixels), 17)

    def test_header(self):
        header = HEADER.read_text(encoding="utf-8")
        rows = re.search(r"constexpr uint64_t cards\[\] = \{\n(.*?)\n\};", header, re.S)
        self.assertIsNotNone(rows)
        entries = []
        for line in rows[1].splitlines():
            match = re.fullmatch(r"    0x([0-9a-f]{16})ULL, // ([A-Z0-9_]+)", line)
            self.assertIsNotNone(match, line)
            entries.append((match[2], int(match[1], 16)))
        self.assertEqual(entries, list(EXPECTED.items()))
        self.assertEqual(len(set(EXPECTED.values())), 17)
        self.assertNotIn(0, EXPECTED.values())
        for name, original in ALIASES.items():
            self.assertIn(f"// {name} is byte-identical to {original}", header)

    def test_existing_keys(self):
        shared = []
        for path in GLIDE.glob("*.h"):
            if path == HEADER:
                continue
            for value in re.findall(
                r"0x([0-9a-fA-F]{16})(?:ULL)?\b", path.read_text(encoding="utf-8")
            ):
                tag = int(value, 16)
                if tag in EXPECTED.values():
                    shared.append((path.name, tag))
        self.assertCountEqual(
            shared,
            [
                ("briefing_large_keys.h", EXPECTED["JPC_I06"]),
            ],
        )

    def test_retail(self):
        try:
            archive = locate() / "TACHYON.PFF"
            stream = archive.open("rb")
        except OSError as exc:
            self.skipTest(f"Retail archive unavailable ({exc})")
        with stream:
            _, entries = directory(
                Region(stream, archive.name, 0, archive.stat().st_size)
            )

            def read(name):
                entry = entries[name + ".PCX"]
                return entry.read(0, entry.size)

            self.assertNotEqual(draw_key(read("JOBGAL08")), EXPECTED["JOBMYS09"])
            for name, key in EXPECTED.items():
                with self.subTest(name=name):
                    raw = read(name)
                    self.assertEqual(draw_key(raw), key)
                    if name in ALIASES:
                        self.assertTrue(
                            raw == read(ALIASES[name]), "Retail alias changed"
                        )

    def test_privacy(self):
        for path in (
            ROOT / "tools/studio/briefings_large_c.py",
            HEADER,
            Path(__file__).resolve(),
            *PLATES.glob("*.png"),
        ):
            with self.subTest(file=path.name):
                self.assertEqual(
                    list(scrub.findings(path.relative_to(ROOT), path.read_bytes())), []
                )

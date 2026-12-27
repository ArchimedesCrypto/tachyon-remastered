"""Batch A Job Board plates, pinned upload order and optional retail verification."""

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
PLATES = ROOT / "assets/studies/briefings_small_a/r01"
GLIDE = ROOT / "tools/glide"
HEADER = GLIDE / "briefing_small_a_keys.h"
EXPECTED = {
    "JOBB10T": 0x6282EC8CE9E18A16,
    "JOBB13T": 0xD2385B2369CC966A,
    "JOBB18T": 0x2843B93B43A8B3DF,
    "JOBB24T": 0xC78F2102F2919D83,
    "JOBB31T": 0x8EB9C121AACD66C0,
    "JOBFR26T": 0x3F4697144E2F3B81,
    "JOBG16T": 0xEC9EA462CC93EF3B,
    "JOBG22T": 0xBD30D4B63E52398B,
    "JOBG23T": 0x24489393FA6FA70D,
    "JOBG26T": 0x47282360855AB822,
    "JOBG32T": 0x8A7EFF9F46A5DC31,
    "JOBGC51B": 0x2F943A82541972BB,
    "JOBI20T": 0x64CD47EA12E222BD,
    "JOBI21T": 0x9D9C3A2938B26DB6,
    "JOBMYS8T": 0xA171566470E7B711,
    "JOBMYS9T": 0xCF5BCC81B6B033D0,
}
ALIASES = {"JOBFR26T": "JOBDI09T", "JOBMYS9T": "JOBGAL8T"}


class SmallBriefingsA(unittest.TestCase):
    def test_plates(self):
        paths = sorted(PLATES.glob("*.png"))
        self.assertEqual([p.name for p in paths], sorted(n.lower() + ".png" for n in EXPECTED))
        pixels = set()
        for path in paths:
            with self.subTest(plate=path.name), Image.open(path, formats=["PNG"]) as im:
                self.assertEqual(im.size, (768, 576))
                self.assertEqual(im.mode, "RGB")
                self.assertFalse(im.is_animated)
                self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 5)
                pixels.add(sha256(im.tobytes()).digest())
                self.assertFalse(im.info)
                data = path.read_bytes()
                self.assertTrue(scrub.strip_png_text(data) == data, "PNG text metadata")
        self.assertEqual(len(pixels), 16)

    def test_header(self):
        header = HEADER.read_text(encoding="utf-8")
        rows = re.search(r"constexpr uint64_t cards\[\] = \{\n(.*?)\n\};", header, re.S)
        self.assertIsNotNone(rows)
        entries = []
        for line in rows[1].splitlines():
            match = re.fullmatch(r"    0x([0-9a-f]{16})ULL, // (JOB[A-Z0-9]+)", line)
            self.assertIsNotNone(match, line)
            entries.append((match[2], int(match[1], 16)))
        self.assertEqual(entries, list(EXPECTED.items()))
        self.assertEqual(len(set(EXPECTED.values())), 16)
        self.assertNotIn(0, EXPECTED.values())
        for name, original in ALIASES.items():
            self.assertIn(f"// {name} is byte-identical to {original}", header)

    def test_existing_keys(self):
        shared = []
        for path in GLIDE.glob("*.h"):
            if path == HEADER:
                continue
            for value in re.findall(r"0x([0-9a-fA-F]{16})(?:ULL)?\b", path.read_text(encoding="utf-8")):
                tag = int(value, 16)
                if tag in EXPECTED.values():
                    shared.append((path.name, tag))
        self.assertCountEqual(
            shared,
            [
                ("briefing_arena_keys.h", EXPECTED["JOBFR26T"]),
                ("briefing_galspan_keys.h", EXPECTED["JOBMYS9T"]),
            ],
        )

    def test_retail(self):
        try:
            archive = locate() / "TACHYON.PFF"
            stream = archive.open("rb")
        except OSError as exc:
            self.skipTest(f"Retail archive unavailable ({exc})")
        with stream:
            _, entries = directory(Region(stream, archive.name, 0, archive.stat().st_size))

            def read(name):
                entry = entries[name + ".PCX"]
                return entry.read(0, entry.size)

            for name, key in EXPECTED.items():
                with self.subTest(name=name):
                    raw = read(name)
                    self.assertEqual(draw_key(raw), key)
                    if name in ALIASES:
                        self.assertTrue(raw == read(ALIASES[name]), "Retail alias changed")

    def test_privacy(self):
        for path in (
            ROOT / "tools/studio/briefings_small_a.py",
            HEADER,
            Path(__file__).resolve(),
            *PLATES.glob("*.png"),
        ):
            with self.subTest(file=path.name):
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), path.read_bytes())), [])

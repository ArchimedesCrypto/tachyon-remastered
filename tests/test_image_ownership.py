"""Keep E14.4 production assignments aligned with the archive ledger."""

from collections import Counter
from pathlib import Path
import re
from struct import unpack_from
import unittest

from PIL import Image, ImageStat


ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/image-ownership.md"
INVENTORY = ROOT / "docs/portraits-news-inventory.md"
PLATES = ROOT / "assets/studies/stills/r01"
NAMES = (
    "loading_vegas", "loading_quarantine", "loading_arena",
    "news_pirate_raid", "news_hypergate", "news_carrier_fleet",
)


class ImageOwnershipTests(unittest.TestCase):
    def test_primary_owners(self):
        ledger = INVENTORY.read_text(encoding="utf-8").split("## Base PCX ledger")[1]
        expected = {}
        counts = Counter()
        stems = set()
        for line in ledger.splitlines():
            if not line.startswith("| E"):
                continue
            label, _, number, names = map(str.strip, line.strip("|").split("|"))
            owner, family = label.split(" ", 1)
            self.assertEqual(expected.setdefault(family, owner), owner)
            entries = names.strip("`").split()
            self.assertEqual(len(entries), int(number))
            for stem in entries:
                self.assertNotIn(stem, stems)
                stems.add(stem)
            counts[family] += len(entries)
        self.assertEqual(len(stems), 1595)

        owners = {}
        totals = Counter()
        table = DOC.read_text(encoding="utf-8").split("## Primary assignments")[1].split("## ")[0]
        for line in table.strip().splitlines()[2:]:
            family, owner, number, use = map(str.strip, line.strip("|").split("|"))
            self.assertNotIn(family, owners)
            self.assertTrue(use)
            owners[family] = owner
            self.assertEqual(int(number), counts[family])
            totals[owner] += int(number)
        self.assertEqual(owners, expected)
        self.assertEqual(totals, {"E05": 48, "E11": 50, "E12": 1, "E13": 797, "E14": 699})

    def test_relative_links(self):
        doc = DOC.read_text(encoding="utf-8")
        self.assertNotIn("file:", doc.lower())
        targets = set()
        for link in re.findall(r"\]\(([^)]+)\)", doc):
            with self.subTest(link=link):
                relative = link.partition("#")[0]
                self.assertNotRegex(relative, r"^[/\\]|:")
                path = (DOC.parent / relative).resolve()
                self.assertIn(ROOT, path.parents)
                self.assertTrue(path.exists())
                targets.add(path)
        self.assertIn(INVENTORY, targets)
        for name in NAMES:
            self.assertIn(PLATES / (name + ".png"), targets)

    def test_sector_plates(self):
        for name in NAMES:
            path = PLATES / (name + ".png")
            with self.subTest(name=name), Image.open(path) as plate:
                self.assertEqual(plate.format, "PNG")
                self.assertEqual(plate.size, (2880, 2160))
                self.assertEqual(plate.mode, "RGB")
                plate.load()
                # Reject even private chunks Pillow might skip, including data after IDAT.
                data = path.read_bytes()
                cursor = 8
                while cursor < len(data):
                    length, kind = unpack_from(">I4s", data, cursor)
                    self.assertIn(kind, (b"IHDR", b"IDAT", b"IEND"))
                    cursor += length + 12
                    if kind == b"IEND":
                        break
                self.assertEqual(cursor, len(data))
                self.assertEqual(kind, b"IEND")
                self.assertGreater(ImageStat.Stat(plate.convert("L")).stddev[0], 8)

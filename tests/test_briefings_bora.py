"""Offline checks for the Bora campaign and regional pass studies."""

import hashlib
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import briefings_bora as bora, scrub


class BoraBriefings(unittest.TestCase):
    def test_draw_keys(self):
        rows = re.findall(
            r'\{"(\w+)", 0x([0-9a-f]{16})ULL\}',
            bora.HEADER.read_text(encoding="ascii"),
        )
        self.assertEqual(len(rows), 15)
        self.assertEqual({stem for stem, _ in rows}, set(bora.SCENES))
        tags = {int(key, 16) for _, key in rows}
        self.assertEqual(len(tags), 15)
        self.assertNotIn(0, tags)
        board = bora.HEADER.with_name("job_board.h").read_text(encoding="utf-8")
        existing = {int(k, 16) for k in re.findall(r"0x([\da-fA-F]+)", board)}
        self.assertFalse(tags & existing)
        # Build 19321, full-size uploads. JOBGAL9T shares the JOBBOR9T row.
        self.assertEqual(
            hashlib.sha256(repr(sorted(rows)).encode("ascii")).hexdigest(),
            "8c1947f1221bde25b68685e8e89689d20d6db96abd208d2496f23273936f029b",
        )

    def test_plates(self):
        files = {p.stem: p for p in bora.OUTPUT.glob("*.png")}
        self.assertEqual(set(files), set(bora.SCENES))
        seen = set()
        for stem, path in files.items():
            with self.subTest(stem=stem), Image.open(path) as image:
                self.assertEqual(image.format, "PNG")
                self.assertEqual(image.size, (768, 576))
                self.assertEqual(image.mode, "RGB")
                self.assertGreater(ImageStat.Stat(image.convert("L")).stddev[0], 8)
                digest = hashlib.sha256(image.tobytes()).digest()
                self.assertNotIn(digest, seen)
                seen.add(digest)

    def test_privacy(self):
        for path in [Path(__file__), Path(bora.__file__), bora.HEADER, *bora.OUTPUT.glob("*.png")]:
            with self.subTest(path=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(bora.ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertEqual(scrub.strip_png_text(data), data)

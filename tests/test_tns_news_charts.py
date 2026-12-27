import hashlib
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import scrub

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/studies/tns_news_charts/r01"
HEADER = ROOT / "tools/glide/tns_news_charts_keys.h"
NAMES = (
    "011A 012 013B 015A 018A 018B 019A 080 MACH TECH VGRA APTI BOR2 CHMP OPEN".split()
)
STEMS = {"NWS_" + name for name in NAMES}


MATTES = {
    "NWS_013B": (0, 255, 6),
    "NWS_015A": (48, 255, 0),
    "NWS_018B": (24, 0, 255),
    "NWS_019A": (6, 0, 255),
    "NWS_080": (0, 255, 0),
    "NWS_APTI": (0, 255, 0),
    "NWS_OPEN": (0, 255, 0),
}


class NewsCharts(unittest.TestCase):
    def test_images(self):
        self.assertEqual({p.stem for p in OUTPUT.glob("*.png")}, STEMS)
        for stem in sorted(STEMS):
            with self.subTest(stem=stem):
                with Image.open(OUTPUT / (stem + ".png")) as image:
                    self.assertEqual(
                        (image.format, image.size, image.mode),
                        ("PNG", (1024, 1024), "RGB"),
                    )
                    # The solid key band must not contribute to picture variance.
                    picture = image.crop((0, 0, 1024, 644))
                    self.assertGreater(
                        ImageStat.Stat(picture.convert("L")).stddev[0], 5
                    )
                    self.assertEqual(
                        image.crop((0, 644, 1024, 1024)).getcolors(1),
                        [(1024 * 380, MATTES.get(stem, (255, 0, 0)))],
                    )

    def test_upload_keys(self):
        entries = re.findall(
            r'\{"(NWS_[A-Z0-9]+)", 0x([0-9a-f]{16})ULL\}',
            HEADER.read_text(encoding="ascii"),
        )
        self.assertEqual(len(entries), 15)
        self.assertEqual(set(dict(entries)), STEMS)
        tags = {int(tag, 16) for _, tag in entries}
        self.assertEqual(len(tags), 15)
        self.assertNotIn(0, tags)
        previous = (HEADER.parent / "tns_news_keys.h").read_text(encoding="ascii")
        self.assertTrue(
            tags.isdisjoint(
                int(tag, 16) for tag in re.findall(r"0x([0-9a-f]{16})ULL", previous)
            )
        )
        # Pin the stem-to-upload mapping independently of table order and whitespace.
        mapping = "\n".join(sorted(f"{stem}={tag}" for stem, tag in entries))
        self.assertEqual(
            hashlib.sha256(mapping.encode("ascii")).hexdigest(),
            "19a6b7004c646bcd36d16b1651ffcad01e05b169fdb50ac2174a6aae12c6783e",
        )

    def test_privacy(self):
        for path in [
            HEADER,
            ROOT / "tools/studio/tns_news_charts.py",
            *OUTPUT.glob("*.png"),
        ]:
            with self.subTest(path=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertEqual(scrub.strip_png_text(data), data)

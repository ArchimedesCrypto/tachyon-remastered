import hashlib
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import scrub

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/studies/tns_news/r01"
HEADER = ROOT / "tools/glide/tns_news_keys.h"
NAMES = "SOL HUB BORA GALS FRON NEP RIP TWI JUMP HAL VEG2 SHUT TRAD LUX BURK PR".split()
STEMS = {"NWS_" + name for name in NAMES}


class NewsPlates(unittest.TestCase):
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
                        len(image.crop((0, 644, 1024, 1024)).getcolors(1) or []), 1
                    )

    def test_upload_keys(self):
        entries = re.findall(
            r'\{"(NWS_[A-Z0-9]+)", 0x([0-9a-f]{16})ULL\}',
            HEADER.read_text(encoding="ascii"),
        )
        self.assertEqual(len(entries), 16)
        self.assertEqual(set(dict(entries)), STEMS)
        tags = {int(tag, 16) for _, tag in entries}
        self.assertEqual(len(tags), 16)
        self.assertNotIn(0, tags)
        # Pin the stem-to-upload mapping independently of table order and whitespace.
        mapping = "\n".join(sorted(f"{stem}={tag}" for stem, tag in entries))
        self.assertEqual(
            hashlib.sha256(mapping.encode("ascii")).hexdigest(),
            "14d9baca70a017c04f32eaa14cf66ea2adaec81cad41a3b2f64b13c9d6808dd6",
        )

    def test_privacy(self):
        for path in [
            HEADER,
            ROOT / "tools/studio/tns_news_plates.py",
            *OUTPUT.glob("*.png"),
        ]:
            with self.subTest(path=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertEqual(scrub.strip_png_text(data), data)

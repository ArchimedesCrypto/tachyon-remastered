import hashlib
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import scrub

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/studies/tns_news_fleet/r01"
HEADER = ROOT / "tools/glide/tns_news_fleet_keys.h"
NAMES = "001 003 004 005 006 007 008 010 011B 013A 014 015B 016 017 019B 020 021 022 023 024".split()
STEMS = {"NWS_" + name for name in NAMES}


KEY_COLORS = {
    "NWS_001": (255, 0, 255),
    "NWS_004": (255, 0, 228),
    "NWS_005": (255, 2, 2),
    "NWS_006": (0, 255, 12),
    "NWS_007": (255, 0, 255),
    **{f"NWS_0{i}": (0, 255, 0) for i in range(20, 24)},
}


class NewsFleet(unittest.TestCase):
    def test_images(self):
        self.assertEqual({p.stem for p in OUTPUT.glob("*.png")}, STEMS)
        pictures = set()
        for stem in sorted(STEMS):
            with self.subTest(stem=stem):
                with Image.open(OUTPUT / (stem + ".png")) as image:
                    self.assertEqual(
                        (image.format, image.size, image.mode),
                        ("PNG", (1024, 1024), "RGB"),
                    )
                    # The solid key band must not contribute to picture variance.
                    picture = image.crop((0, 0, 1024, 644))
                    pictures.add(hashlib.sha256(picture.tobytes()).digest())
                    self.assertGreater(
                        ImageStat.Stat(picture.convert("L")).stddev[0], 5
                    )
                    self.assertEqual(
                        image.crop((0, 644, 1024, 1024)).getcolors(1),
                        [(1024 * 380, KEY_COLORS.get(stem, (255, 0, 0)))],
                    )

        self.assertEqual(len(pictures), len(STEMS))

    def test_upload_keys(self):
        entries = re.findall(
            r'\{"(NWS_[A-Z0-9]+)", 0x([0-9a-f]{16})ULL\}',
            HEADER.read_text(encoding="ascii"),
        )
        self.assertEqual(len(entries), 20)
        self.assertEqual(set(dict(entries)), STEMS)
        tags = {int(tag, 16) for _, tag in entries}
        self.assertEqual(len(tags), 20)
        self.assertNotIn(0, tags)
        # Pin the stem-to-upload mapping independently of table order and whitespace.
        mapping = "\n".join(sorted(f"{stem}={tag}" for stem, tag in entries))
        self.assertEqual(
            hashlib.sha256(mapping.encode("ascii")).hexdigest(),
            "6f62c4b02e9015dadce4174073b10877a4799e148a92dcdd79fe2d77a954a87e",
        )

    def test_privacy(self):
        for path in [
            HEADER,
            ROOT / "tools/studio/tns_news_fleet.py",
            *OUTPUT.glob("*.png"),
        ]:
            with self.subTest(path=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertEqual(scrub.strip_png_text(data), data)

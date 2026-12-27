import hashlib
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import scrub

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/studies/tns_news_extra_a/r01"
HEADER = ROOT / "tools/glide/tns_news_extra_a_keys.h"
NAMES = "022B 025 040A 075A 075B 075C 076 076B 077 077B BOR GAL1 IMG1 IMG2 IMG3 IMG4 IMG5".split()
STEMS = {"NWS_" + name for name in NAMES}
KEY_COLORS = {
    "NWS_040A": (255, 0, 255),
    "NWS_075A": (255, 0, 12),
    "NWS_075B": (0, 255, 36),
    "NWS_075C": (0, 36, 255),
    **{
        "NWS_" + n: (0, 255, 0) for n in "022B 076 076B 077 IMG2 IMG3 IMG4 IMG5".split()
    },
}


class NewsExtraA(unittest.TestCase):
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
        self.assertEqual(len(entries), 17)
        self.assertEqual(set(dict(entries)), STEMS)
        tags = {int(tag, 16) for _, tag in entries}
        self.assertEqual(len(tags), 17)
        self.assertNotIn(0, tags)
        # Pin the stem-to-upload mapping independently of table order and whitespace.
        mapping = "\n".join(sorted(f"{stem}={tag}" for stem, tag in entries))
        self.assertEqual(
            hashlib.sha256(mapping.encode("ascii")).hexdigest(),
            "1f5b8bb311bda2fc7f02d96c1f9c3a02083aaa799b1f82d0fecb82c610d75c47",
        )

    def test_privacy(self):
        for path in [
            HEADER,
            ROOT / "tools/studio/tns_news_extra_a.py",
            *OUTPUT.glob("*.png"),
        ]:
            with self.subTest(path=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertEqual(scrub.strip_png_text(data), data)

import hashlib
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import scrub

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/studies/tns_news_extra_b/r01"
HEADER = ROOT / "tools/glide/tns_news_extra_b_keys.h"
NAMES = "IMG6 JWIN LAB LUXA LUXB OLD ONRL RRY1 SG1 SG2 SIS SIS2 SOLG SUSN TKBK TYCO VTER".split()
STEMS = {"NWS_" + name for name in NAMES}
KEY_COLORS = {
    "NWS_LUXA": (0, 255, 36),
    "NWS_LUXB": (0, 255, 30),
    "NWS_SG1": (36, 255, 0),
    "NWS_SG2": (18, 255, 0),
    "NWS_SUSN": (0, 255, 54),
    **{"NWS_" + n: (0, 255, 0) for n in ("ONRL", "SIS", "SIS2", "TYCO")},
}


class NewsExtraB(unittest.TestCase):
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
                    x, y = (32, 20) if stem == "NWS_SOLG" else (0, 0)
                    picture = image.crop((x, y, 1024, y + 644))
                    pictures.add(hashlib.sha256(picture.tobytes()).digest())
                    self.assertGreater(
                        ImageStat.Stat(picture.convert("L")).stddev[0], 5
                    )
                    matte = KEY_COLORS.get(stem, (255, 0, 0))
                    image.paste(matte, (x, y, 1024, y + 644))
                    self.assertEqual(image.getcolors(1), [(1024**2, matte)])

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
        for other in HEADER.parent.glob("tns_news*_keys.h"):
            if other != HEADER:
                existing = {
                    int(v, 16)
                    for v in re.findall(
                        r"0x([0-9a-fA-F]{16})ULL", other.read_text(encoding="ascii")
                    )
                }
                self.assertTrue(tags.isdisjoint(existing), other.name)
        # Pin the stem-to-upload mapping independently of table order and whitespace.
        mapping = "\n".join(sorted(f"{stem}={tag}" for stem, tag in entries))
        self.assertEqual(
            hashlib.sha256(mapping.encode("ascii")).hexdigest(),
            "26b3de2caca1e80718f028dabab4b45adbba84f1fc2c10102221cb698a471a2e",
        )

    def test_privacy(self):
        for path in [
            HEADER,
            ROOT / "tools/studio/tns_news_extra_b.py",
            *OUTPUT.glob("*.png"),
        ]:
            with self.subTest(path=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertEqual(scrub.strip_png_text(data), data)

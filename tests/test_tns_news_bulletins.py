"""Offline checks for the sixteen TNS logo, advertisement and bulletin plates."""

import re
import unittest

import numpy as np
from PIL import Image

from tools.studio import scrub, tns_news_bulletins as wave


STEMS = tuple("nws_" + s for s in "009 bih clas cmi cult gat gsbn lit lsl mwb1 mwb2 navi neb ober pps vict".split())


class BulletinTests(unittest.TestCase):
    def test_plates(self):
        self.assertEqual(wave.STEMS, STEMS)
        self.assertEqual({p.stem for p in wave.OUT.glob("*.png")}, set(STEMS))
        for name in STEMS:
            with self.subTest(name=name), Image.open(wave.OUT / f"{name}.png", formats=["PNG"]) as image:
                self.assertEqual((image.mode, image.size), ("RGB", (1024, 1024)))
                self.assertFalse(image.info)
                rgb = np.asarray(image, float)
                self.assertGreater(rgb[:644].std(), 10)
                self.assertGreater(len(np.unique(rgb[:644].reshape(-1, 3), axis=0)), 24)  # Antialiased, not flat fills.
                # Filtering at the window edge must not pull in the empty band.
                np.testing.assert_array_equal(rgb[644:652], np.repeat(rgb[643:644], 8, 0))
                self.assertFalse(rgb[652:].any())

    def test_plates_are_distinct(self):
        self.assertEqual(len({(wave.OUT / f"{name}.png").read_bytes() for name in STEMS}), len(STEMS))

    def test_keys(self):
        rows = re.findall(r'\{"(NWS_\w+)", 0x([0-9a-f]{16})ULL\}', wave.HEADER.read_text(encoding="ascii"))
        self.assertEqual([stem.lower() for stem, _ in rows], list(STEMS))
        tags = {tag for _, tag in rows}
        self.assertEqual(len(tags), len(STEMS))
        for path in wave.HEADER.parent.glob("*_keys.h"):
            if path != wave.HEADER:
                with self.subTest(header=path.name):
                    self.assertFalse(tags & set(re.findall(r"0x([0-9a-f]{16})", path.read_text(encoding="utf-8").lower())))

    def test_draw_key(self):
        """Index zero hashes as a clear word and the rest as opaque ARGB1555."""
        image = Image.new("P", (2, 1))
        image.putpalette([255, 0, 0, 8, 16, 248] + [0] * 762)
        image.putpixel((1, 0), 1)
        tag = 14695981039346656037
        for byte in (0, 0, 0x5F, 0x84):
            tag = ((tag ^ byte) * 1099511628211) % 2**64
        self.assertEqual(wave.draw_key(image), tag)

    def test_privacy(self):
        plates = [wave.OUT / f"{name}.png" for name in STEMS]
        for path in (*plates, wave.HEADER, wave.ROOT / "tools/studio/tns_news_bulletins.py"):
            with self.subTest(path=path.name):
                data = path.read_bytes()
                self.assertFalse(list(scrub.findings(path.relative_to(wave.ROOT), data)))
                if path.suffix == ".png":
                    self.assertEqual(data, scrub.strip_png_text(data))


if __name__ == "__main__":
    unittest.main()

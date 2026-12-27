"""Offline checks for the sixteen TNS breaking news story plates and their draw keys."""

import re
import unittest

import numpy as np
from PIL import Image

from tools.studio import scrub, tns_news_story as story


KEYS = story.HEADER.read_text("ascii")


class NewsStoryTests(unittest.TestCase):
    def test_plates(self):
        self.assertEqual(len(set(story.STEMS)), 16)
        self.assertEqual({path.stem for path in story.OUT.glob("*.png")}, set(story.STEMS))
        for name in story.STEMS:
            with self.subTest(name=name):
                path = story.OUT / f"{name}.png"
                with Image.open(path, formats=["PNG"]) as image:
                    self.assertEqual((image.size, image.mode), ((1024, 1024), "RGB"))
                    self.assertFalse(image.info)
                    plate = np.asarray(image, dtype=float)
                # Every part of the news window carries a picture, not a flat fill.
                window = plate[: story.ROWS]
                self.assertGreater(window.std(), 15)
                self.assertGreater(window.mean(), 5)
                self.assertGreater(np.ptp(window.mean(2)), 150)
                self.assertGreater(window[:, 256:768].std(), 15)
                # The gutter repeats the last row and the hidden band stays black.
                edge = story.ROWS + story.GUTTER
                np.testing.assert_array_equal(plate[story.ROWS : edge], np.repeat(window[-1:], story.GUTTER, 0))
                self.assertFalse(plate[edge:].any())

    def test_plates_differ(self):
        small = {}
        for name in story.STEMS:
            with Image.open(story.OUT / f"{name}.png") as image:
                small[name] = np.asarray(image.resize((64, 64), Image.BOX), dtype=float)
        for i, a in enumerate(story.STEMS):
            for b in story.STEMS[i + 1 :]:
                with self.subTest(pair=(a, b)):
                    self.assertGreater(np.abs(small[a] - small[b]).mean(), 5)

    def test_keys(self):
        rows = re.findall(r'\{"(NWS_\w+)", 0x([0-9a-f]{16})ULL\}', KEYS)
        self.assertEqual([stem.lower() for stem, _ in rows], list(story.STEMS))
        tags = {int(tag, 16) for _, tag in rows}
        self.assertEqual(len(tags), 16)
        self.assertNotIn(0, tags)
        for path in sorted(story.HEADER.parent.glob("*.h")):
            if path != story.HEADER:
                with self.subTest(header=path.name):
                    other = {int(tag, 16) for tag in re.findall(r"0x([0-9a-f]+)ULL\b", path.read_text("utf8"), re.I)}
                    self.assertFalse(tags & other)

    def test_draw_key(self):
        image = Image.new("P", (2, 1))
        image.putpalette([255, 255, 255, 8, 16, 248])
        image.putdata([0, 1])
        # Index zero uploads as clear and the other texel as 0x845f, low byte first.
        tag = 14695981039346656037
        for byte in (0x00, 0x00, 0x5F, 0x84):
            tag = ((tag ^ byte) * 1099511628211) % 2**64
        self.assertEqual(story.draw_key(image), tag)

    def test_privacy(self):
        plates = [story.OUT / f"{name}.png" for name in story.STEMS]
        for path in plates:
            data = path.read_bytes()
            self.assertEqual(scrub.strip_png_text(data), data)
        for path in (*plates, story.HEADER, story.ROOT / "tools/studio/tns_news_story.py"):
            with self.subTest(path=path.name):
                self.assertFalse(list(scrub.findings(path.relative_to(story.ROOT), path.read_bytes())))


if __name__ == "__main__":
    unittest.main()

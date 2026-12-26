"""Offline checks of the E14.2 comm portrait pilot."""

from itertools import combinations
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

from tools.studio import portraits, scrub

ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "assets/studies/portraits/r01"
TALK = [f"agtspk{k}" for k in range(1, 5)]
NAMES = ["jakeface", *TALK, "galgen1", "solcom1", "piraspk1", "cathspk1"]
# Clear cells at each end of the first rows of a 128 pixel comm window
INSETS = (11, 8, 6, 5, 4, 3, 2, 2, 1, 1, 1, 0)


def pixels(name):
    with Image.open(PLATES / f"{name}.png", formats=["PNG"]) as image:
        return np.asarray(image.convert("RGBA")).astype(int)


class PortraitTests(unittest.TestCase):
    def test_complete_rgba_set(self):
        self.assertEqual({p.stem for p in PLATES.iterdir()}, set(NAMES))
        self.assertEqual(set(portraits.NAMES), set(NAMES))
        for name in NAMES:
            with self.subTest(name=name):
                with Image.open(PLATES / f"{name}.png", formats=["PNG"]) as image:
                    self.assertEqual((image.mode, image.size), ("RGBA", (512, 512)))
                # Guard against blank, clipped or flat renders.
                color = pixels(name)[64:448, 64:448, :3]
                self.assertGreater(color.std(), 25)
                self.assertGreater(color.mean(), 25)
                self.assertLess((color.min(2) > 250).mean(), 0.02)

    def test_rounded_comm_window(self):
        expected = np.asarray(portraits.window())
        for name in NAMES:
            with self.subTest(name=name):
                alpha = pixels(name)[..., 3]
                np.testing.assert_array_equal(alpha, expected)
                for corner in (alpha, alpha[::-1], alpha[:, ::-1], alpha[::-1, ::-1]):
                    self.assertEqual(corner[0, 0], 0)
                    for row, inset in enumerate(INSETS):
                        edge = np.argmax(corner[row * 4 + 2] >= 128) / 4
                        self.assertLessEqual(abs(edge - inset), 1, row)
                self.assertTrue((alpha[56:-56] == 255).all())
                self.assertTrue((alpha[:, 56:-56] == 255).all())

    def test_talk_loop(self):
        frames = {name: pixels(name)[..., :3] for name in TALK}
        for a, b in combinations(TALK, 2):
            with self.subTest(pair=(a, b)):
                change = np.abs(frames[a] - frames[b]).mean()
                self.assertGreater(change, 0.5)
                # The loop moves one officer. It never swaps the shot.
                self.assertLess(change, 20)
        lit = []
        for frame in frames.values():
            lamp = frame[155:200, 205:310]
            lit.append(((lamp[..., 0] > 170) & (lamp[..., 1] < 120)).sum())
        # The last frame breaks the brow lamp into its two ends.
        self.assertGreater(min(lit[:3]), 1.5 * lit[3])
        self.assertGreater(lit[3], 0)

    def test_no_private_metadata(self):
        for name in NAMES:
            with self.subTest(name=name):
                path = PLATES / f"{name}.png"
                data = path.read_bytes()
                self.assertEqual(data, scrub.strip_png_text(data))
                self.assertNotIn(b"eXIf", data)
                self.assertFalse(list(scrub.findings(path.relative_to(ROOT), data)))
                with Image.open(path) as image:
                    self.assertFalse(image.info)


if __name__ == "__main__":
    unittest.main()

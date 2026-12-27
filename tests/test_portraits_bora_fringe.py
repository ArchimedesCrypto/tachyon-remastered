"""Offline checks for the seven Bora and Fringe speaker loops."""

from itertools import combinations
import unittest

import numpy as np
from PIL import Image

from tools.studio import portraits, portraits_bora_fringe as wave, scrub


SPEAKERS = ("bernspk", "borafsp", "boramsp", "bosdspk", "celspek", "mishspk", "obuspk")


def pixels(name):
    with Image.open(portraits.STUDIES / f"{name}.png", formats=["PNG"]) as image:
        return np.asarray(image.convert("RGB"), float)


class BoraFringeTests(unittest.TestCase):
    def test_plates(self):
        names = tuple(f"{s}{k}" for s in SPEAKERS for k in range(1, 5))
        self.assertEqual(wave.NAMES, names)
        alpha = np.asarray(portraits.window())
        for name in names:
            with self.subTest(name=name):
                path = portraits.STUDIES / f"{name}.png"
                with Image.open(path, formats=["PNG"]) as image:
                    self.assertEqual((image.mode, image.size), ("RGBA", (512, 512)))
                    np.testing.assert_array_equal(np.asarray(image.getchannel("A")), alpha)
                    self.assertFalse(image.info)
                data = path.read_bytes()
                self.assertEqual(data, scrub.strip_png_text(data))
                self.assertFalse(list(scrub.findings(path.relative_to(portraits.ROOT), data)))

    def test_talk_loops(self):
        for speaker in SPEAKERS:
            frames = [pixels(f"{speaker}{k}") for k in range(1, 5)]
            for a, b in combinations(range(4), 2):
                with self.subTest(speaker=speaker, frames=(a + 1, b + 1)):
                    change = np.abs(frames[a] - frames[b]).mean()
                    self.assertGreater(change, 0.5)
                    self.assertLess(change, 20)

    def test_signal(self):
        for name in wave.NAMES:
            with self.subTest(name=name):
                rgb = pixels(name)[32:-32, 32:-32]
                self.assertGreater(rgb.std(), 25)
                self.assertGreater(rgb.mean(), 25)
                self.assertLess((rgb.min(2) > 250).mean(), 0.02)
                # Remove slow illumination changes and measure the four-row raster
                # independently of phase. The Sol pilot uses a clean transmission.
                rows = np.diff(rgb.mean(axis=(1, 2)), n=2)
                strength = abs(np.mean(rows * np.exp(0.5j * np.pi * np.arange(rows.size))))
                if name.startswith("obuspk"):
                    self.assertLess(strength, 0.5)
                else:
                    self.assertGreater(strength, 1)

    def test_bora_paint_and_rangefinder(self):
        for speaker, channel in (("borafsp", 0), ("boramsp", 1)):
            for k in range(1, 5):
                with self.subTest(speaker=speaker, frame=k):
                    rgb = pixels(f"{speaker}{k}")
                    crown = rgb[35:110, 238:390]
                    self.assertGreater((crown[..., channel] - crown[..., 1 - channel] > 45).sum(), 400)
                    lens = rgb[204:257, 176:245]
                    self.assertGreater(((lens[..., 0] > 180) & (lens[..., 1] < 115)).sum(), 35)


if __name__ == "__main__":
    unittest.main()

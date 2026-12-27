"""Offline plate, motion and privacy checks for the E14.3 wingmen."""

from itertools import combinations
import unittest

import numpy as np
from PIL import Image

from tools.studio import portraits, portraits_wingmen_special as wingmen, scrub


class WingmenTests(unittest.TestCase):
    def test_retail_keys(self):
        expected = {prefix: tuple(prefix + k for k in "1234")
                    for prefix in ("pixispk", "suspk", "taraspk", "toraspk", "wing1sp")}
        expected["wing2sp"] = ("wing2spa", "wing2spb", "wing2spc", "wing2spd")
        self.assertEqual(wingmen.LOOPS, expected)

    def test_delivery(self):
        with Image.open(portraits.STUDIES / "agtspk1.png") as pilot:
            alpha = pilot.getchannel("A").tobytes()
        for loop in wingmen.LOOPS.values():
            for phase, name in enumerate(loop):
                with self.subTest(name=name):
                    path = portraits.STUDIES / f"{name}.png"
                    data = path.read_bytes()
                    self.assertEqual(data, scrub.strip_png_text(data))
                    self.assertFalse(list(scrub.findings(path.relative_to(portraits.ROOT), data)))
                    with Image.open(path, formats=["PNG"]) as image:
                        self.assertEqual((image.mode, image.size), ("RGBA", (512, 512)))
                        self.assertFalse(image.info)
                        self.assertEqual(image.getchannel("A").tobytes(), alpha)
                        rgb = np.asarray(image)[64:448, 64:448, :3]
                        self.assertGreater(rgb.std(), 25)
                        self.assertGreater(rgb.mean(), 25)
                        self.assertLess((rgb.min(2) > 250).mean(), .02)
                        # The shared raster advances its four-row pattern each frame.
                        rows = rgb.mean((1, 2))
                        wave = np.cos((np.arange(len(rows)) + .5 + phase) * np.pi / 2)
                        self.assertGreater((rows * wave).mean(), .5)

    def test_talk_motion(self):
        for key, loop in wingmen.LOOPS.items():
            with self.subTest(key=key):
                frames = []
                for name in loop:
                    with Image.open(portraits.STUDIES / f"{name}.png") as image:
                        frames.append(np.asarray(image.convert("RGB"), dtype=np.int16))
                for a, b in combinations(frames, 2):
                    # Downsample the central helmet to distinguish actual movement from static.
                    delta = (a - b)[96:416, 96:416].reshape(40, 8, 40, 8, 3)
                    self.assertGreater(np.abs(delta.mean((1, 3))).mean(), 1)
                    self.assertLess(np.abs(a - b).mean(), 20)
                if key == "taraspk":
                    signal = [a[206:246, 176:216, 0].mean() for a in frames]
                    self.assertGreater(signal[1], signal[2] + 5)
                else:
                    # The right eye loses its white catchlight during the blink.
                    glints = [(a[212:239, 288:335].min(2) > 145).sum() for a in frames]
                    self.assertEqual(glints.pop(wingmen.BLINK[key]), 0)
                    self.assertGreater(min(glints), 0)


if __name__ == "__main__":
    unittest.main()

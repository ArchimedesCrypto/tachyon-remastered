"""Offline checks for the seven GalSpan, Sol and pilot comm loops."""

from itertools import combinations
import unittest

import numpy as np
from PIL import Image

from tools.studio import portraits, portraits_galspan_sol as wave, scrub


SPEAKERS = ("dorspk", "kcspek", "noltspk", "randspk", "ryanspk", "samspk", "solman")


class PortraitLoopTests(unittest.TestCase):
    def test_complete_plates(self):
        expected = tuple(f"{key}{i}" for key in SPEAKERS for i in range(1, 5))
        self.assertEqual(wave.NAMES, expected)
        with Image.open(portraits.STUDIES / "agtspk1.png") as pilot:
            window = np.asarray(pilot.getchannel("A"))
        for name in expected:
            with self.subTest(name=name):
                path = portraits.STUDIES / f"{name}.png"
                with Image.open(path, formats=["PNG"]) as image:
                    self.assertEqual((image.size, image.mode), ((512, 512), "RGBA"))
                    np.testing.assert_array_equal(image.getchannel("A"), window)
                    center = np.asarray(image)[64:-64, 64:-64, :3]
                    self.assertGreater(center.mean(), 25)
                    self.assertGreater(center.std(), 25)
                    self.assertLess((center.min(2) > 250).mean(), .02)
                    self.assertFalse(image.info)
                    # A 5% cosine has a normalized projection of 0.025.
                    # The active scanline moves by one row every talk frame.
                    phase = int(name[-1]) - 1
                    rows = np.asarray(image.convert("L"), dtype=float)[56:-56].mean(axis=1)
                    carrier = np.cos(np.pi * (np.arange(len(rows)) + .5 + phase) / 2)
                    self.assertAlmostEqual(np.mean(rows * carrier) / rows.mean(), .025, delta=.01)
                data = path.read_bytes()
                self.assertEqual(scrub.strip_png_text(data), data)
                self.assertFalse(list(scrub.findings(path.relative_to(portraits.ROOT), data)))

    def test_talk_motion(self):
        # Average out the four-pixel scanline cycle before checking head motion.
        for key in SPEAKERS:
            frames = []
            compositions = []
            for name in wave.LOOPS[key]:
                with Image.open(portraits.STUDIES / f"{name}.png") as image:
                    small = image.convert("RGB").resize((128, 128), Image.BOX)
                    frames.append(np.asarray(small, dtype=float)[16:112, 16:112])
                    compositions.append(np.asarray(small.resize((32, 32), Image.BOX)).ravel())
            for a, b in combinations(range(4), 2):
                with self.subTest(speaker=key, frames=(a+1, b+1)):
                    difference = np.abs(frames[a] - frames[b])
                    self.assertGreater(np.percentile(difference, 99), 8)
                    # A three-pixel nod can move a whole eyelid or grille.
                    # Check that the overall composition remains the same.
                    correlation = np.corrcoef(compositions[a], compositions[b])[0, 1]
                    self.assertGreater(correlation, .8)

    def test_rand_transmission_lamp(self):
        lit = []
        for name in wave.LOOPS["randspk"]:
            with Image.open(portraits.STUDIES / f"{name}.png") as image:
                lamp = np.asarray(image, dtype=int)[135:180, 213:320]
                red, green, blue, _ = lamp.transpose(2, 0, 1)
                lit.append(((red > 180) & (red - np.maximum(green, blue) > 70)).sum())
        self.assertGreater(min(lit), 0)
        self.assertGreater(lit[2], max(lit[:2]) * 1.3)
        self.assertGreater(lit[3], lit[2] * 1.2)


if __name__ == "__main__":
    unittest.main()

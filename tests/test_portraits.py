"""Offline checks of the E14.2 comm portraits and their talk loops."""

from itertools import combinations
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

from tools.studio import portraits, scrub

ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "assets/studies/portraits/r01"
SPEAKERS = ("agtspk", "galgen", "solcom", "piraspk", "cathspk")
TALK = {speaker: [f"{speaker}{k}" for k in range(1, 5)] for speaker in SPEAKERS}
NAMES = ["jakeface", *sum(TALK.values(), [])]
# Clear cells at each end of the first rows of a 128 pixel comm window
INSETS = (11, 8, 6, 5, 4, 3, 2, 2, 1, 1, 1, 0)


def pixels(name):
    with Image.open(PLATES / f"{name}.png", formats=["PNG"]) as image:
        return np.asarray(image.convert("RGBA")).astype(int)


def comb(name):
    """Depth of the 30 retail scanlines, of the rows between them, and the static."""
    grey = pixels(name)[24:488, 24:488, :3].mean(2)
    # One scanline spans 17 rows. The median over columns rejects drawn edges.
    total = np.cumsum(np.pad(grey, ((9, 8), (0, 0)), "edge"), 0)
    row = np.median(grey / ((total[17:] - total[:-17]) / 17 + 1), 1) - 1
    y = np.arange(24, 488) + 0.5
    wave = [2 * (row * np.cos(2 * np.pi * n * (y - 2) / 512)).mean() for n in (24, 30, 36)]
    return wave[1], max(abs(wave[0]), abs(wave[2])), np.median(np.abs(np.diff(grey, axis=1)))


class PortraitTests(unittest.TestCase):
    def test_complete_rgba_set(self):
        # Other speakers share this folder.
        self.assertEqual(len(NAMES), 21)
        self.assertLessEqual(set(NAMES), {p.stem for p in PLATES.glob("*.png")})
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

    def test_talk_loops(self):
        for speaker, names in TALK.items():
            frames = [pixels(name)[..., :3] for name in names]
            # Averaging 8 pixel blocks removes the static and leaves real movement.
            calm = [f.reshape(64, 8, 64, 8, 3).mean((1, 3)) for f in frames]
            for a, b in combinations(range(4), 2):
                with self.subTest(speaker=speaker, pair=(a + 1, b + 1)):
                    self.assertGreater(np.abs(calm[a] - calm[b]).mean(), 0.5)
                    # The loop moves one pilot. It never swaps the shot.
                    self.assertLess(np.abs(frames[a] - frames[b]).mean(), 20)

    def test_galspan_crown(self):
        # Each helmet projects the blue centre and its two black horns at
        # a different pitch. Sample well inside the paint across the nod.
        for key, x, y, radius in (
            ("galgen", 264, 54, 60), ("kcspek", 265, 32, 67),
            ("bernspk", 240, 51, 51), ("celspek", 264, 48, 60),
            ("toraspk", 280, 87, 48),
        ):
            for frame in range(1, 5):
                with self.subTest(key=key, frame=frame):
                    rgb = pixels(f"{key}{frame}")[..., :3]
                    centre = rgb[y-6:y+6, x-9:x+9].mean((0, 1))
                    self.assertGreater(centre[2] - centre[0], 18)
                    for side in (-1, 1):
                        u = x + round(side * radius * .81)
                        horn = rgb[y+2:y+10, u-3:u+3].mean((0, 1))
                        self.assertLess(horn[2], centre[2] - 10)

    def test_agt_crossbar(self):
        for name in TALK["agtspk"]:
            with self.subTest(name=name):
                rgb = pixels(name)[..., :3]
                bar = rgb[99:106, 257:270].mean()
                stem = rgb[118:126, 259:267].mean()
                self.assertGreater(bar, stem + 55)

    def test_agt_brow_lamp(self):
        lit = []
        for name in TALK["agtspk"]:
            lamp = pixels(name)[155:200, 205:310]
            lit.append(((lamp[..., 0] > 170) & (lamp[..., 1] < 120)).sum())
        # The last frame breaks the brow lamp into its two ends.
        self.assertGreater(min(lit[:3]), 1.5 * lit[3])
        self.assertGreater(lit[3], 0)

    def test_bora_blink(self):
        green = []
        for name in TALK["cathspk"]:
            eye = pixels(name)[205:235, 295:345]
            green.append((eye[..., 1] > eye[..., 0] - 8).sum())
        # Red leads green everywhere in the skin, but hardly at all in the olive iris.
        self.assertGreater(min(green[:3]), 150)
        self.assertLess(green[3], 10)

    def test_solcom_harness_lamps(self):
        red = []
        for name in TALK["solcom"]:
            lamp = pixels(name)[365:430, 95:140]
            red.append(((lamp[..., 0] > 180) & (lamp[..., 1] < 130)).sum())
        self.assertGreater(red[0], 2 * max(red[1:]))

    def test_comm_scanlines_and_static(self):
        clean = comb("jakeface")
        for name in NAMES[1:]:
            with self.subTest(name=name):
                lines, beside, static = comb(name)
                self.assertGreater(lines, 0.03)
                self.assertLess(lines, 0.12)
                self.assertGreater(lines, 2.5 * beside)
                self.assertGreater(static, 2 * clean[2])
        self.assertLess(clean[0], 0.02)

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

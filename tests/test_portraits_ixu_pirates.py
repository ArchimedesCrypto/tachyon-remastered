"""Offline checks for the E14.3 IXU and pirate transmissions."""

from itertools import combinations
import unittest

import numpy as np
from PIL import Image

from tools.studio import portraits, portraits_ixu_pirates as wave, scrub

SPEAKERS = ("ixu3spk", "ixu4spk", "ixuspek", "demnspk", "madspk", "mercspk")


def frames(name):
    for i in range(1, 5):
        yield portraits.STUDIES / f"{name}{i}.png"


class TransmissionTests(unittest.TestCase):
    def test_plate_contract(self):
        self.assertEqual(set(SPEAKERS), set(wave.BUILDERS))
        self.assertEqual(set(SPEAKERS), set(wave.POSES))
        with Image.open(portraits.STUDIES / "agtspk1.png") as pilot:
            mask = np.array(pilot.getchannel("A"))
        for name in SPEAKERS:
            self.assertEqual(len(wave.POSES[name]), 4)
            for path in frames(name):
                with self.subTest(frame=path.stem), Image.open(path, formats=["PNG"]) as im:
                    self.assertEqual((im.mode, im.size), ("RGBA", (512, 512)))
                    np.testing.assert_array_equal(im.getchannel("A"), mask)
                    rgb = np.asarray(im)[64:448, 64:448, :3]
                    self.assertGreater(rgb.std(), 25)
                    self.assertGreater(rgb.mean(), 25)
                    self.assertLess((rgb.min(2) > 250).mean(), .02)

    def test_privacy(self):
        for name in SPEAKERS:
            for path in frames(name):
                with self.subTest(frame=path.stem):
                    data = path.read_bytes()
                    self.assertEqual(data, scrub.strip_png_text(data))
                    self.assertFalse(list(scrub.findings(path.relative_to(portraits.ROOT), data)))
                    with Image.open(path) as im:
                        self.assertFalse(im.info)

    def test_subtle_motion(self):
        for name in SPEAKERS:
            loop = []
            for path in frames(name):
                with Image.open(path) as im:
                    # Suppress grain and CRT lines before measuring movement.
                    loop.append(np.asarray(im.convert("RGB").resize((128, 128), Image.BOX), float))
            for a, b in combinations(range(4), 2):
                with self.subTest(speaker=name, frames=(a+1, b+1)):
                    difference = np.abs(loop[a]-loop[b])
                    self.assertGreater(difference[20:90, 36:88].mean(), 1)
                    self.assertLess(difference.mean(), 20)

    def test_ixu_sensors(self):
        # Eye centres in the original 128-unit layout, from left to right.
        for name, y, left, right in (("ixu3spk", 32, 54, 73), ("ixu4spk", 32, 51, 69),
                                     ("ixuspek", 28, 50, 67)):
            for path in frames(name):
                with self.subTest(frame=path.stem), Image.open(path) as im:
                    for x in (left, right):
                        eye = np.asarray(im)[4*y-10:4*y+12, 4*x-16:4*x+16]
                        self.assertGreater(((eye[..., 0] > 180) & (eye[..., 1] < 130)).sum(), 85)

    def test_helmet_markings(self):
        for name in ("demnspk", "madspk", "mercspk"):
            for path in frames(name):
                with self.subTest(frame=path.stem), Image.open(path) as im:
                    rgb = np.asarray(im, dtype=int)[..., :3]
                    if name == "mercspk":
                        visor = rgb[230:270, 145:360]
                        cartridge = rgb[320:364, 232:270]
                        self.assertGreater(cartridge.mean() - visor.mean(), 50)
                    else:
                        # Diagonal paint on the right of the Demon crown and left of the raider's.
                        crown = rgb[72:154, 254:343] if name == "demnspk" else rgb[92:169, 207:295]
                        r, g, b = crown.transpose(2, 0, 1)
                        self.assertGreater(((r > g + 50) & (r > b + 90)).sum(), 250)

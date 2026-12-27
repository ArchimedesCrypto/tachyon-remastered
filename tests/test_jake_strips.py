"""Offline E14 animation, plate, privacy and draw-key checks."""

import re
import unittest

import numpy as np
from PIL import Image

from tools.studio import jake_strips as jake, scrub


class JakeStripTests(unittest.TestCase):
    def test_plates(self):
        expected = {"face": ("RGB", (2880, 2160)), "tns_fina": ("RGB", (1024, 1024))}
        for theme in ("amber", "violet", "green"):
            expected["jake_keyframe_" + theme] = ("RGBA", (512, 512))
            expected["jake_strip_sheet_" + theme] = ("RGB", (1792, 1280))
        self.assertEqual({p.stem for p in jake.OUT.iterdir()}, set(expected))
        for name, spec in expected.items():
            with self.subTest(name=name):
                path = jake.OUT / (name + ".png")
                data = path.read_bytes()
                self.assertEqual(data, scrub.strip_png_text(data))
                self.assertFalse(list(scrub.findings(path.relative_to(jake.ROOT), data)))
                with Image.open(path, formats=["PNG"]) as im:
                    self.assertEqual((im.mode, im.size), spec)
                    self.assertFalse(im.info)
                    self.assertGreater(np.asarray(im.convert("L")).std(), 16)

    def test_reveal(self):
        for theme in ("amber", "violet", "green"):
            with self.subTest(theme=theme):
                with Image.open(jake.OUT / f"jake_strip_sheet_{theme}.png") as sheet:
                    frames = (
                        np.asarray(sheet)
                        .reshape(5, 256, 7, 256, 3)
                        .transpose(0, 2, 1, 3, 4)
                        .reshape(35, 256, 256, 3)
                    )
                offset = int(theme == "amber")
                for start in (10 - offset, 22 - offset):
                    np.testing.assert_array_equal(frames[start], frames[start + 1])
                    np.testing.assert_array_equal(frames[start], frames[start + 2])
                self.assertEqual(np.array_equal(frames[33], frames[34]), bool(offset))
                # Beam travel at the edge of the field, clear of the face.
                for start, rows in (
                    (13, [24, 56, 89, 122, 155, 188, 220, 246]),
                    (25, [33, 66, 100, 133, 166, 199, 232]),
                ):
                    for i, row in enumerate(rows, start - offset):
                        bar = frames[i, 2:, 19:26, 1].mean(axis=1)
                        lit = np.where(bar > 160)[0]
                        self.assertGreater(len(lit), 6)
                        self.assertAlmostEqual(lit.mean() + 2, row, delta=2)
                with Image.open(jake.OUT / f"jake_keyframe_{theme}.png") as key:
                    reduced = key.convert("RGB").resize((256, 256), Image.Resampling.LANCZOS)
                    np.testing.assert_array_equal(frames[28 - offset], np.asarray(reduced))
                self.assertGreater(frames[34, 40:65, 110:140, 0].mean(), 100)

    def test_keys(self):
        header = (jake.ROOT / "tools/glide/jake_strip_keys.h").read_text()
        keys = re.findall(r"0x([0-9a-f]{16})ULL", header)
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(
            keys,
            [
                "245dbeec0b19f1f4",
                "03b0cd98b6c7db33",
                "159ea6ce24b5729b",
                "67d9777d45b62325",
                "28fc1523f087a33f",
                "39406d13253b4d9e",
                "1f90dc3371b62325",
                "b3061747a0384504",
                "08db7064637fa504",
                "4770d230642f15f8",
                "35074c2b62a18015",
                "cbcad499f04f9146",
            ],
        )
        for name, key, hero in zip(("JAKE", "JAKEA", "JAKEG"), keys[-3:], (28, 27, 28)):
            self.assertIn(f"Strip {name} = {{0x{key}ULL, 256, 10240, 35, 7, {hero}}}", header)


if __name__ == "__main__":
    unittest.main()

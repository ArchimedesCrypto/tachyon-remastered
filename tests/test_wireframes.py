"""Offline checks for the loadout plates and Steam level-zero tags."""
from pathlib import Path
import re
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TAGS = dict(zip("ARC CLY CUT MAK MHK MSE ORN PEG PHX PSD WHM".split(), """
a064821d0a11d91d a4ea5812f9980942 0820ec00d0b87877 5ff0fb99306ac60c
dcca0be45319ad65 a081c76fc7b664a2 d6db5e8ae45be055 654828afd6a47eb2
8bfa4ad1d3a67945 e10350d5543de807 8981d26966198e75
""".split()))


class Wireframes(unittest.TestCase):
    def test_plates(self):
        folder = ROOT / "assets/studies/wireframes/r01"
        self.assertEqual({p.stem for p in folder.glob("*.png")}, {"WIRE_" + k for k in TAGS})
        for path in folder.glob("*.png"):
            with self.subTest(plate=path.name), Image.open(path) as image:
                self.assertEqual(image.format, "PNG")
                self.assertEqual(image.size, (512, 512))
                self.assertEqual(image.mode, "RGBA")
                self.assertFalse(image.text)
                self.assertEqual(image.getchannel("A").getextrema(), (0, 255))
                self.assertGreater(image.getchannel("G").getextrema()[1], 200)
                left, top, right, bottom = image.getbbox()
                self.assertGreater(right - left, 200)
                self.assertGreater(bottom - top, 350)
                self.assertLess(right, 410)

    def test_draw_keys(self):
        header = (ROOT / "tools/glide/wire_keys.h").read_text(encoding="ascii")
        rows = re.findall(r'\{"WIRE_([A-Z]{3})", 0x([0-9a-f]{16})ULL\}', header)
        self.assertEqual(len(rows), 11)
        self.assertEqual(len({tag for _, tag in rows}), 11)
        self.assertEqual(dict(rows), TAGS)

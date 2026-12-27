"""Build 19321 campaign art checks. No install or graphics device required."""

from importlib.util import find_spec
import re
import unittest

from tools.studio import briefings_galspan as galspan, scrub


# Full upload hashes, including the padding outside the displayed 126 x 94 area.
EXPECTED = {
    "JOBGAL7T": 0xEB9724BB472C4127,
    "JOBGAL8T": 0xCF5BCC81B6B033D0,
    "JOBGAL9T": 0xE71F3587CB59416D,
    "JOBGC01T": 0x7B2C0F4D7BF010C4,
    "JOBGC02T": 0x563F6F51774153A8,
    "JOBGC03T": 0x41255212462DE13F,
    "JOBGC04T": 0x31467D774A14C7CC,
    "JOBGC05T": 0x7FCDC54818CEC303,
    "JOBGC06T": 0x89A1AEB098914AAD,
    "JOBGC07T": 0xADBDE1281C3E06A1,
    "JOBGC08T": 0xD537F40DCE1B5491,
    "JOBGC10T": 0x868B041C167C7F61,
    "JOBGC41T": 0xB869A4B5E42C3425,
    "JOBGC51T": 0x7855761FE66EC0F6,
}


class GalSpanBriefings(unittest.TestCase):
    def test_draw_keys(self):
        header = galspan.HEADER.read_text(encoding="ascii")
        rows = re.findall(r'\{"(\w+)", 0x([0-9a-f]{16})ULL\}', header)
        self.assertEqual(len(rows), len(EXPECTED))
        self.assertEqual({name: int(key, 16) for name, key in rows}, EXPECTED)
        keys = {int(key, 16) for _, key in rows}
        self.assertEqual(len(keys), len(rows))
        board = galspan.HEADER.with_name("job_board.h").read_text(encoding="utf-8")
        existing = {int(key, 16) for key in re.findall(r"0x([0-9a-fA-F]{16})", board)}
        self.assertTrue(existing)
        self.assertFalse(keys & existing)

    def test_inventory_and_privacy(self):
        self.assertEqual(galspan.SCENES.keys(), EXPECTED.keys())
        plates = list(galspan.OUTPUT.glob("*.png"))
        self.assertEqual({p.stem for p in plates}, EXPECTED.keys())
        for path in [galspan.HEADER, *plates]:
            with self.subTest(path=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(galspan.ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertEqual(scrub.strip_png_text(data), data)

    @unittest.skipUnless(find_spec("PIL"), "Install Pillow to check pixels")
    def test_images(self):
        from PIL import Image, ImageStat

        for name in EXPECTED:
            with self.subTest(name=name), Image.open(galspan.OUTPUT / (name + ".png")) as plate:
                self.assertEqual((plate.format, plate.mode, plate.size), ("PNG", "RGB", (768, 576)))
                self.assertGreater(ImageStat.Stat(plate.convert("L")).var[0], 25)

"""Offline checks for the sixteen story cards and their level-zero draw tags."""

from hashlib import sha256
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import scrub


ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "assets/studies/briefings_story/r01"
GLIDE = ROOT / "tools/glide"

# Keep the archive-derived associations stable even if two header rows are swapped.
EXPECTED = {
    "JOBI12T": 0x28DF44BC315FA036,
    "JOBI14T": 0x5E2049D2EEDC288A,
    "JOBI19T": 0xA6AE79900242DF9C,
    "JOBI25T": 0xE006F29EED06BD96,
    "JOBI27T": 0xF38CA8655E1B6E08,
    "JOBI28T": 0xC2A830916393B470,
    "JOBI29T": 0x222C49C7E5CAD64E,
    "JOBI30T": 0x98D5C97302BB6007,
    "JOBI33T": 0xCE47759107F7D153,
    "JOBI47T": 0x593AC29BCF6B8721,
    "JOBI48T": 0x3D4D3CAA4CE1F4C7,
    "JPC_I06T": 0xE215DD87329885BE,
    "JPICHALY": 0x69B4546554E1C254,
    "JPICKUIP": 0xE93C104F4D3A3A75,
    "JOBFR24T": 0x3397DB21DE08752D,
    "JPICFRIG": 0x03D91E842DBD76D5,
}


class StoryBriefings(unittest.TestCase):
    def test_plates(self):
        paths = sorted(PLATES.glob("*.png"))
        self.assertEqual({p.name for p in paths}, {stem + ".png" for stem in EXPECTED})
        pixels = set()
        for path in paths:
            with self.subTest(plate=path.name), Image.open(path, formats=["PNG"]) as im:
                self.assertEqual(im.size, (768, 576))
                self.assertEqual(im.mode, "RGB")
                self.assertFalse(im.is_animated)
                self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 5)
                pixels.add(sha256(im.tobytes()).digest())
        self.assertEqual(len(pixels), 16)

    def test_draw_keys(self):
        header = (GLIDE / "briefing_story_keys.h").read_text(encoding="utf-8")
        board = (GLIDE / "job_board.h").read_text(encoding="utf-8")
        rows = re.findall(r"0x([0-9a-fA-F]{16})ULL,\s*// (\w+)", header)
        self.assertEqual(len(rows), 16)
        self.assertEqual({name: int(tag, 16) for tag, name in rows}, EXPECTED)
        tags = [int(value, 16) for value in re.findall(r"0x[0-9a-fA-F]+", header)]
        self.assertEqual(len(tags), 16)
        self.assertEqual(len(set(tags)), 16)
        self.assertNotIn(0, tags)
        existing = {int(value, 16) for value in re.findall(r"0x[0-9a-fA-F]+", board)}
        self.assertFalse(existing.intersection(tags))

    def test_clean_files(self):
        for path in [
            ROOT / "tools/studio/briefings_story.py",
            GLIDE / "briefing_story_keys.h",
            Path(__file__).resolve(),
            *PLATES.glob("*.png"),
        ]:
            with self.subTest(file=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertTrue(scrub.strip_png_text(data) == data, "PNG text metadata")

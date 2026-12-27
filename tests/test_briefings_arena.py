"""Offline checks for the sixteen arena and freelance cards and their level-zero draw tags."""

from hashlib import sha256
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import scrub


ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "assets/studies/briefings_arena/r01"
GLIDE = ROOT / "tools/glide"

# Keep the archive-derived associations stable even if two header rows are swapped.
EXPECTED = {
    "JOBI34T": 0xE3D13BE570764EEF,
    "JOBI35T": 0x25F554D2C071F35C,
    "JOBI36T": 0x4ECC2983F43AFFF4,
    "JOBI37T": 0x67B5A9276E387855,
    "JOBI38T": 0x447F343DE218BDE5,
    "JOBI39T": 0xA7020157AA8F1B41,
    "JOBI40T": 0x04EBFAED88092358,
    "JOBI41T": 0xC555E90B0BC0FB4C,
    "JOBDI08T": 0xB39E1E559469F5B0,
    "JOBDI09T": 0x3F4697144E2F3B81,
    "JOBDI10T": 0x8D176391AA312726,
    "JOBFR25T": 0xFC99329360CAB796,
    "JOBFR27T": 0x271838C297D623FD,
    "JOBB05T": 0xB658B1CE691101B3,
    "JOBB09T": 0xC1281DBB0CCA2D1B,
    "JOBG07T": 0xAB8412A8314B9FAF,
}


class ArenaBriefings(unittest.TestCase):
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
        header = (GLIDE / "briefing_arena_keys.h").read_text(encoding="utf-8")
        rows = re.findall(r"0x([0-9a-fA-F]{16})ULL,\s*// (\w+)", header)
        self.assertEqual(len(rows), 16)
        self.assertEqual(
            [(name, int(tag, 16)) for tag, name in rows], list(EXPECTED.items())
        )
        tags = [int(value, 16) for value in re.findall(r"0x[0-9a-fA-F]+", header)]
        self.assertEqual(len(tags), 16)
        self.assertEqual(len(set(tags)), 16)
        self.assertNotIn(0, tags)
        for path in [GLIDE / "job_board.h", *GLIDE.glob("briefing_*_keys.h")]:
            if path.name == "briefing_arena_keys.h":
                continue
            with self.subTest(header=path.name):
                values = re.findall(r"0x[0-9a-fA-F]+", path.read_text(encoding="utf-8"))
                self.assertTrue(values)
                # JOBFR26T is byte-identical to JOBDI09T in the archive.
                aliases = {EXPECTED["JOBDI09T"]} if path.name == "briefing_small_a_keys.h" else set()
                self.assertEqual(set(tags).intersection(int(value, 16) for value in values), aliases)

    def test_clean_files(self):
        for path in [
            ROOT / "tools/studio/briefings_arena.py",
            GLIDE / "briefing_arena_keys.h",
            Path(__file__).resolve(),
            *PLATES.glob("*.png"),
        ]:
            with self.subTest(file=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertTrue(
                        scrub.strip_png_text(data) == data, "PNG text metadata"
                    )

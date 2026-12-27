"""Offline checks for the sixteen large cards and their level-zero draw tags."""

from hashlib import sha256
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import scrub


ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "assets/studies/briefings_large/r01"
GLIDE = ROOT / "tools/glide"

# Keep the archive-derived associations stable even if two header rows are swapped.
EXPECTED = {
    "JOBI03": 0xDDBEFF9409353EA2,
    "JOBI06": 0xE9113B1C6E275459,
    "JOBI19": 0xBF4CFED407294F8A,
    "JOBI25": 0x60A9CA9AA8E61F03,
    "JPC_I02": 0x7CA53BBEEC02AA65,
    "JPC_I21": 0x308FFF5A24C56E8A,
    "JOBBC01": 0xE4D627038E66A321,
    "JOBBC05": 0x25F9446996A2E021,
    "JOBI01B": 0x56A5FEDCFE52810F,
    "JOBGC01": 0x1D3F98FBA34F12E5,
    "JOBGC04": 0xAF947EC20F22AEAC,
    "JOB_BDST": 0xFD9635508B98747F,
    "JOB_GDST": 0x208114158888A673,
    "JOB_GFRG": 0xD100B6371D433369,
    "JOB_GSCV": 0x071F9BC57E87318B,
    "JPICBURK": 0x4E0153D5D304A002,
}


class LargeBriefings(unittest.TestCase):
    def test_plates(self):
        paths = sorted(PLATES.glob("*.png"))
        self.assertEqual({p.name for p in paths}, {stem + ".png" for stem in EXPECTED})
        pixels = set()
        for path in paths:
            with self.subTest(plate=path.name), Image.open(path, formats=["PNG"]) as im:
                self.assertEqual(im.size, (1280, 805))
                self.assertEqual(im.mode, "RGB")
                self.assertFalse(im.is_animated)
                self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 5)
                pixels.add(sha256(im.tobytes()).digest())
        self.assertEqual(len(pixels), 16)

    def test_draw_keys(self):
        header = (GLIDE / "briefing_large_keys.h").read_text(encoding="utf-8")
        rows = re.findall(r"0x([0-9a-fA-F]{16})ULL,\s*// (\w+)", header)
        self.assertEqual(len(rows), 16)
        self.assertEqual({name: int(tag, 16) for tag, name in rows}, EXPECTED)
        tags = [int(value, 16) for value in re.findall(r"0x[0-9a-fA-F]+", header)]
        self.assertEqual(len(tags), 16)
        self.assertEqual(len(set(tags)), 16)
        self.assertNotIn(0, tags)
        self.assertEqual([name for tag, name in rows], list(EXPECTED))
        for path in [GLIDE / "job_board.h", *GLIDE.glob("briefing*keys.h")]:
            if path.name == "briefing_large_keys.h":
                continue
            with self.subTest(header=path.name):
                contents = path.read_text(encoding="utf-8")
                existing = {int(v, 16) for v in re.findall(r"0[xX][0-9a-fA-F]+", contents)}
                # Batch C's JPC_I06 is the same retail PCX as JOBI06.
                aliases = {EXPECTED["JOBI06"]} if path.name == "briefing_large_c_keys.h" else set()
                self.assertEqual(existing.intersection(tags), aliases)

    def test_clean_files(self):
        for path in [
            ROOT / "tools/studio/briefings_large.py",
            GLIDE / "briefing_large_keys.h",
            Path(__file__).resolve(),
            *PLATES.glob("*.png"),
        ]:
            with self.subTest(file=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertTrue(scrub.strip_png_text(data) == data, "PNG text metadata")

"""Offline E15.3 checks. No retail installation or Blender required."""

from fractions import Fraction
from pathlib import Path
import re
import struct
import unittest

from tools.studio.contract import png_size

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "assets/studies/cinematics/r01"
GUIDE = ROOT / "docs/intro-pilot.md"


class IntroPilotTests(unittest.TestCase):
    def test_edit_list_and_audio_extent(self):
        guide = GUIDE.read_text(encoding="utf-8")
        rows = re.findall(
            r"^\| (\d+|Black [A-D]) \| (\d+) \| (\d+) \| (\d+/15) \| (\d+/15) \|",
            guide,
            re.MULTILINE,
        )
        cursor = 0
        starts = []
        for shot, first, last, start, end in rows:
            self.assertEqual(int(first), cursor)
            self.assertEqual(Fraction(start), Fraction(cursor, 15))
            self.assertGreaterEqual(int(last), cursor)
            if shot.isdigit():
                starts.append(cursor)
            cursor = int(last) + 1
            self.assertEqual(Fraction(end), Fraction(cursor, 15))
        self.assertEqual(starts, [37, 63, 503, 659, 704, 755, 872])
        self.assertEqual(cursor, 936)
        self.assertEqual(Fraction(cursor, 15), Fraction("62.400"))
        step = Fraction(22050, 15)
        self.assertEqual(step, 1470)
        picture_end = cursor * step
        decoded = 1434 * 960
        self.assertEqual(decoded - picture_end, 720)
        tail_ms = (decoded - picture_end) * 1000 / 22050
        self.assertEqual(round(tail_ms, 3), Fraction("32.653"))
        self.assertIn(f"Keep all {decoded:,} decoded samples", guide)
        self.assertIn("Omit `-shortest`", guide)

    def test_review_frames(self):
        for aspect, width in (("4x3", 2880), ("16x9", 3840)):
            with self.subTest(aspect=aspect):
                data = (PACK / f"intro_shot_{aspect}.png").read_bytes()
                self.assertEqual(png_size(data, 3840), (width, 2160))
                self.assertEqual(data[25], 2)  # IHDR truecolor RGB

    def test_packed_scene(self):
        data = (PACK / "intro_shot.blend").read_bytes()
        self.assertEqual(data[:12], b"BLENDER-v303")
        for sep in (b"\\", b"/"):
            self.assertNotIn(sep.join((b":", b"Users", b"")), data)
        # Walk the 64-bit little-endian Blender blocks through the end marker.
        header = struct.Struct("<4sIQII")
        offset = 12
        codes = []
        while offset < len(data):
            code, size, *_ = header.unpack_from(data, offset)
            codes.append(code.rstrip(b"\0"))
            offset += header.size + size
        self.assertEqual(offset, len(data))
        self.assertEqual(codes[-2:], [b"DNA1", b"ENDB"])
        for code in (b"SC", b"CA", b"ME", b"AC", b"IM"):
            self.assertIn(code, codes)
        self.assertNotIn(b"LI", codes)
        self.assertEqual(data.count(b"\x89PNG\r\n\x1a\n"), codes.count(b"IM"))

    def test_pilot_links(self):
        links = re.findall(r"\]\(([^)]+)\)", GUIDE.read_text(encoding="utf-8"))
        for link in links:
            self.assertFalse(Path(link).is_absolute())
            self.assertTrue((GUIDE.parent / link).is_file(), link)
        for suffix in (".blend", "_4x3.png", "_16x9.png"):
            self.assertIn("../assets/studies/cinematics/r01/intro_shot" + suffix, links)

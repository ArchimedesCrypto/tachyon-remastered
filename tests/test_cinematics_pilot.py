"""Offline checks of the E15 cinematics production pilot."""

from importlib.util import find_spec
from pathlib import Path
import re
import struct
import unittest

from tools.studio.cinematics_pilot import SHOTS, gate_pose
from tools.studio.contract import png_size
from tools.studio.scrub import findings

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "assets/studies/cinematics_pilot/r01"
DOC = ROOT / "docs/cinematics-pilot.md"
FRAMES = {
    **{f"intro_shot{i}": (2880, 2160) for i in range(1, 5)},
    "intro_hero_16x9": (3840, 2160),
    **{f"tcg_gate_{i}": (2880, 2160) for i in range(1, 5)},
    **{f"departure_{i}": (2880, 2160) for i in range(1, 5)},
}


class CinematicsPilotTests(unittest.TestCase):
    def test_exactly_thirteen_rgb_plates_without_metadata(self):
        self.assertEqual(set(SHOTS), set(FRAMES))
        self.assertEqual({p.name for p in PACK.iterdir()}, {f"{n}.png" for n in FRAMES})
        self.assertEqual(len(FRAMES), 13)
        for name, size in FRAMES.items():
            with self.subTest(frame=name):
                data = (PACK / f"{name}.png").read_bytes()
                self.assertEqual(png_size(data, 3840), size)
                self.assertEqual((data[24], data[25]), (8, 2))
                offset = 8
                while offset < len(data):
                    length, kind = struct.unpack_from(">I4s", data, offset)
                    self.assertIn(kind, (b"IHDR", b"IDAT", b"IEND"))
                    offset += length + 12
                self.assertEqual(offset, len(data))

    @unittest.skipUnless(find_spec("PIL"), "Install Pillow to check plate pixels")
    def test_plates_hold_a_picture(self):
        from PIL import Image, ImageStat

        for name in FRAMES:
            with self.subTest(frame=name), Image.open(PACK / f"{name}.png") as image:
                self.assertGreater(ImageStat.Stat(image.convert("L")).stddev[0], 8)

    def test_guide_links_are_relative_and_present(self):
        links = re.findall(r"\]\(([^)]+)\)", DOC.read_text(encoding="utf-8"))
        for link in links:
            with self.subTest(link=link):
                self.assertNotRegex(link, r"^(?:[a-zA-Z][\w+.-]*:|[/\\])")
                self.assertTrue((DOC.parent / link.split("#")[0]).resolve().is_file())
        for name in FRAMES:
            self.assertIn(f"../assets/studies/cinematics_pilot/r01/{name}.png", links)

    def test_no_private_or_retail_material(self):
        paths = [DOC, Path(__file__).resolve(), ROOT / "tools/studio/cinematics_pilot.py", *PACK.iterdir()]
        for path in paths:
            with self.subTest(path=path.name):
                self.assertEqual(list(findings(path.relative_to(ROOT), path.read_bytes())), [])

    def test_gate_clock(self):
        self.assertEqual(gate_pose(0), (0, 0, 0, 0))
        self.assertEqual(gate_pose(5.99)[3], 0)
        self.assertAlmostEqual(gate_pose(6)[3], 0.1)
        hinge, boom, blade, iris = gate_pose(9.5)
        self.assertEqual((hinge, boom, blade), (60, 0, 0))
        self.assertAlmostEqual(iris, 1)
        self.assertEqual(gate_pose(11.75)[:3], (60, 15, 15))
        self.assertEqual(gate_pose(13.75)[:3], (60, 15, 38.5))
        self.assertEqual(gate_pose(99), gate_pose(13.75))


if __name__ == "__main__":
    unittest.main()

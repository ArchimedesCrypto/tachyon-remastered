"""Offline checks for the E14 cargo and inventory studies."""

import hashlib
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import cargo_icons, scrub


class CargoIcons(unittest.TestCase):
    def test_draw_keys(self):
        rows = re.findall(
            r'\{"(\w+)", 0x([0-9a-f]{16})ULL\}',
            cargo_icons.HEADER.read_text(encoding="ascii"),
        )
        self.assertEqual(len(rows), 35)
        self.assertEqual({stem for stem, _ in rows}, set(cargo_icons.VIEWS))
        self.assertEqual(len({tag for _, tag in rows}), 35)
        # Pin the verified retail mapping, including which key belongs to each item.
        self.assertEqual(
            hashlib.sha256(repr(sorted(rows)).encode("ascii")).hexdigest(),
            "975b567ea1623d84adcf4bd6df825c10a1eb11ccf19c8e686b287a6f64157f5f",
        )

    def test_pictures(self):
        files = {p.stem: p for p in cargo_icons.OUTPUT.glob("*.png")}
        self.assertEqual(len(files), 35)
        self.assertEqual(set(files), set(cargo_icons.VIEWS))
        seen = set()
        for stem, path in files.items():
            with self.subTest(stem=stem), Image.open(path) as image:
                self.assertEqual(image.format, "PNG")
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.size, (512, 512))
                alpha = image.getchannel("A")
                self.assertEqual(alpha.getextrema(), (0, 255))
                visible = alpha.point(lambda a: 255 if a >= 128 else 0)
                detail = ImageStat.Stat(image.convert("L"), visible)
                self.assertGreater(detail.count[0], 1000)
                self.assertGreater(detail.stddev[0], 8)
                # Padding and placement matter because the game samples a subrectangle.
                left, top, right, bottom = cargo_icons.VIEWS[stem][:4]
                x0, y0, x1, y1 = alpha.getbbox()
                self.assertAlmostEqual((x0 + x1) / 2, 2 * (left + right), delta=6)
                self.assertAlmostEqual((y0 + y1) / 2, 2 * (top + bottom), delta=6)
                digest = hashlib.sha256(image.tobytes()).digest()
                self.assertNotIn(digest, seen)
                seen.add(digest)

    def test_privacy(self):
        for path in [cargo_icons.HEADER, *cargo_icons.OUTPUT.glob("*.png")]:
            with self.subTest(path=path.name):
                data = path.read_bytes()
                self.assertEqual(
                    list(scrub.findings(path.relative_to(cargo_icons.ROOT), data)), []
                )
                if path.suffix == ".png":
                    self.assertEqual(scrub.strip_png_text(data), data)

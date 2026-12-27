"""Offline checks for the square recruitment roster and its Glide upload tags."""

import hashlib
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tools.studio import scrub, wingmen_portraits as wingmen


NAMES = {f"wing{i:02d}" for i in range(21)} | {"wing01a"}


class WingmenPortraits(unittest.TestCase):
    def test_roster(self):
        paths = sorted(wingmen.OUT.glob("*.png"))
        self.assertEqual({p.name for p in paths}, {f"{n}.png" for n in NAMES})
        thumbnails = set()
        for path in paths:
            with self.subTest(path.name), Image.open(path) as image:
                self.assertEqual(image.format, "PNG")
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.size, (512, 512))
                # The roster fills a square, including the dark cabin corners.
                self.assertEqual(image.getchannel("A").getextrema(), (255, 255))
                grey = image.convert("L")
                for box in ((128, 56, 384, 248), (128, 248, 384, 424)):
                    self.assertGreater(ImageStat.Stat(grey.crop(box)).stddev[0], 12)
                thumbnails.add(grey.resize((32, 32)).tobytes())
                self.assertFalse(image.text)
                data = path.read_bytes()
                self.assertEqual(scrub.strip_png_text(data), data)
        self.assertEqual(len(thumbnails), 22)

    def test_keys(self):
        entries = re.findall(r'\{"(WING\w+)", 0x([0-9a-f]{16})ULL\}', wingmen.HEADER.read_text())
        self.assertEqual(len(entries), 22)
        self.assertEqual({n for n, _ in entries}, {n.upper() for n in NAMES})
        self.assertEqual(len({tag for _, tag in entries}), 22)
        # Pin the name-to-tag mapping verified with scalar PCX palette packing,
        # including the zero right margin and 36 blank rows of the Glide upload.
        canonical = "".join(n + tag for n, tag in sorted(entries)).encode("ascii")
        self.assertEqual(
            hashlib.sha256(canonical).hexdigest(),
            "3d1ea8bc818e40b42b1bfd2ff1dd4875bf6e3b2cb16889f2b0b25b8b1322dc7a",
        )

    def test_upload_layout(self):
        image = Image.new("P", (92, 92))
        image.putpalette([255, 255, 255, 248, 128, 8] + [0] * 762)
        image.putpixel((91, 91), 1)
        # Opaque red 31, green 16, blue 1 at the last active texel.
        buf = bytearray(128 * 128 * 2)
        start = 2 * (91 * 128 + 91)
        buf[start : start + 2] = b"\x01\xfe"
        expected = 0xCBF29CE484222325
        for byte in buf:
            expected = ((expected ^ byte) * 0x100000001B3) % (1 << 64)
        self.assertEqual(wingmen.draw_key(image), expected)

    def test_privacy(self):
        files = [Path(__file__), Path(wingmen.__file__), wingmen.HEADER, *wingmen.OUT.glob("*.png")]
        for path in files:
            with self.subTest(path.name):
                relative = path.resolve().relative_to(wingmen.ROOT)
                self.assertEqual(list(scrub.findings(relative, path.read_bytes())), [])

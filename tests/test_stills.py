"""Offline verification of the E14 RGB plates, including on hosts without Pillow."""

from pathlib import Path
from struct import unpack_from
from unittest import TestCase
import zlib

from tools.studio.contract import png_size


ROOT = Path(__file__).resolve().parents[1] / "assets/studies/stills/r01"


def scanlines(data, width):
    """Reverse PNG predictors on validated, non-interlaced RGB8 rows."""
    compressed = bytearray()
    cursor = 8
    while cursor < len(data):
        length, kind = unpack_from(">I4s", data, cursor)
        if kind == b"IDAT":
            compressed.extend(data[cursor + 8 : cursor + 8 + length])
        cursor += length + 12
    raw = zlib.decompress(compressed)
    stride = width * 3 + 1
    previous = bytes(stride - 1)
    for start in range(0, len(raw), stride):
        mode = raw[start]
        row = bytearray(raw[start + 1 : start + stride])
        if mode:
            for i, value in enumerate(row):
                left = row[i - 3] if i >= 3 else 0
                above = previous[i]
                if mode == 1:
                    predictor = left
                elif mode == 2:
                    predictor = above
                elif mode == 3:
                    predictor = (left + above) // 2
                else:
                    corner = previous[i - 3] if i >= 3 else 0
                    estimate = left + above - corner
                    predictor = min((left, above, corner), key=lambda n: abs(estimate - n))
                row[i] = (value + predictor) & 255
        yield row
        previous = row


class StillsTests(TestCase):
    def test_standalone_plates(self):
        sizes = {
            "loading_sol": (2880, 2160),
            "loading_bora": (2880, 2160),
            "loading_galspan": (2880, 2160),
            "nws_megagate": (768, 576),
            "nws_galspan_fleet": (768, 576),
            "nws_bora_fleet": (768, 576),
            "nws_medical": (768, 576),
            "nws_mining": (768, 576),
            "nws_science": (768, 576),
        }
        for name, size in sizes.items():
            with self.subTest(name=name):
                data = (ROOT / (name + ".png")).read_bytes()
                self.assertEqual(png_size(data, 2880), size)
                self.assertEqual(data[25], 2, "expected RGB without alpha")
                # Several dark and bright samples in the same channel rule out
                # solid colors and isolated hot pixels. png_size checked every row.
                dark, bright = [0] * 3, [0] * 3
                for row in scanlines(data, size[0]):
                    for channel in range(3):
                        samples = row[channel::3]
                        dark[channel] += sum(v < 16 for v in samples)
                        bright[channel] += sum(v > 165 for v in samples)
                    if any(min(a, b) >= 16 for a, b in zip(dark, bright)):
                        break
                else:
                    self.fail("insufficient dynamic range")

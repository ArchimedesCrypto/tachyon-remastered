"""Decode the project's own static, dimension-checked RGB artwork."""

from struct import Struct
from zlib import crc32

HEADER = Struct("<4s4I")


def encode(magic, index, spec, path):
    from PIL import Image

    name, w, h = spec
    with Image.open(path, formats=["PNG"]) as im:
        if im.size != (w, h) or im.mode != "RGB" or im.is_animated:
            raise ValueError(f"Expected a static {w} by {h} RGB surface for {name}")
        pixels = im.tobytes()
    return HEADER.pack(magic, index, w, h, crc32(pixels)) + pixels

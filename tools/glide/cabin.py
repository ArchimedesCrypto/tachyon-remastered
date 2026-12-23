"""Prepare just the two occupied bands of the original forward cabin render."""

from pathlib import Path
from struct import Struct
from zlib import crc32

SOURCE = Path(__file__).resolve().parents[2] / "assets/studies/cabin/r01/forward.png"
SABLE = SOURCE.parents[2] / "sable" / "r01" / "cabin" / "forward.png"
HEADER = Struct("<4s5I")
WIDTH, HEIGHT, ABOVE, BELOW = 2880, 2160, 216, 1404


def pack(path=SOURCE):
    from PIL import Image

    with Image.open(path, formats=["PNG"]) as image:
        if image.mode != "RGBA" or image.size != (WIDTH, HEIGHT) or image.is_animated:
            raise ValueError("The cabin requires a static 2880 by 2160 RGBA render")
        # Reject a nontransparent flight window, including stray lighting or denoise data.
        alpha = image.getchannel("A")
        if alpha.crop((0, ABOVE, WIDTH, BELOW)).getbbox() is not None:
            raise ValueError("The cabin intrudes on the flight window")
        roof = image.crop((0, 0, WIDTH, ABOVE))
        deck = image.crop((0, BELOW, WIDTH, HEIGHT))
        for band in [roof, deck]:
            if band.getchannel("A").getextrema() != (0, 255):
                raise ValueError("The cabin band needs opaque and transparent areas")
        pixels = roof.tobytes() + deck.tobytes()
    return HEADER.pack(b"CAB1", WIDTH, HEIGHT, ABOVE, BELOW, crc32(pixels)) + pixels

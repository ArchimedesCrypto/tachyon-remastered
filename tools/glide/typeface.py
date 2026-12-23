"""Build an independent ASCII mask for flight lettering from an open font."""

from io import BytesIO
from pathlib import Path

from .sources import ROOT, Source

BARLOW = (
    "https://raw.githubusercontent.com/google/fonts/"
    "a04e6ec99c9aed70c07bcefd8ef4de8b17673cdc/ofl/barlowsemicondensed/"
)
FACE = Source(
    "BarlowSemiCondensed-SemiBold.ttf",
    BARLOW + "BarlowSemiCondensed-SemiBold.ttf",
    109772,
    "bd299f4bc5b44d30be8d42e9bad3a5df7d66af1cd55d0ed72a8b8916360a1424",
)
LICENSE = Source(
    "OFL.txt",
    BARLOW + "OFL.txt",
    4377,
    "186d750eb496a4c17a76385f82be6aea2ac1cf2de074a811d63786cf374ea73f",
)
CELL = 64
SIZE = 52
BASELINE = 47
CACHE = ROOT / "sources" / "type"


def rasterize(data):
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.truetype(BytesIO(data), SIZE, layout_engine=ImageFont.Layout.BASIC)
    image = Image.new("L", (CELL * 16, CELL * 8))
    draw = ImageDraw.Draw(image)
    extents = []
    for code in range(128):
        if not 33 <= code <= 126:
            extents.append((0, 0, 0, 0))
            continue
        x = CELL * (code % 16)
        y = CELL * (code // 16)
        dst = (x + CELL // 2, y + BASELINE)
        box = draw.textbbox(dst, chr(code), font=font, anchor="ms")
        if not (x < box[0] < box[2] < x + CELL and y < box[1] < box[3] < y + CELL):
            raise ValueError(f"Font overflow at ASCII {code}")
        draw.text(dst, chr(code), font=font, fill=255, anchor="ms")
        ink = image.crop((x, y, x + CELL, y + CELL)).getbbox()
        if not ink or min(ink[:2]) < 2 or max(ink[2:]) > CELL - 2:
            raise ValueError(f"Invalid or clipped glyph at ASCII {code}")
        extents.append(ink)
    return image, extents


def embed(directory: Path, fetch=False):
    face = FACE.read(CACHE, fetch)
    terms = LICENSE.read(CACHE, fetch)
    mask, bounds = rasterize(face)
    with (directory / "face.inc").open("x", encoding="ascii", newline="\n") as output:
        output.write("// Barlow Semi Condensed SemiBold. SIL OFL 1.1. See build LICENSE.\n")
        output.write("static const unsigned char metrics[128][4] = {\n")
        for box in bounds:
            output.write("{" + ",".join(map(str, box)) + "},\n")
        output.write("};\nstatic const unsigned char alpha[512*1024] = {\n")
        pixels = mask.tobytes()
        for start in range(0, len(pixels), 128):
            output.write(",".join(map(str, pixels[start : start + 128])) + ",\n")
        output.write("};\n")
    with (directory / "LICENSE").open("ab") as license_file:
        license_file.write(b"\n\nBarlow Semi Condensed SemiBold\n\n" + terms)

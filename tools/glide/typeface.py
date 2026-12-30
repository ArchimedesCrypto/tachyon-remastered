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


# ASCII hmtx and GPOS kern lookups 0 and 1 from the SHA-pinned face,
# in units of 1/1000 em. Pillow BASIC on Windows ignores GPOS. Group
# identical pairs so clean builds need neither RAQM nor fontTools.
ADVANCES = (
    200, 302, 315, 642, 501, 802, 635, 153, 298, 298, 380, 465, 232, 364, 242, 417,
    509, 313, 488, 478, 522, 478, 479, 440, 484, 480, 304, 266, 465, 465, 465, 456,
    789, 552, 542, 533, 545, 513, 489, 537, 557, 243, 512, 549, 493, 627, 588, 544,
    526, 521, 537, 513, 516, 557, 540, 771, 538, 528, 480, 366, 417, 366, 439, 457,
    213, 478, 498, 477, 498, 484, 333, 490, 491, 235, 231, 478, 219, 747, 491, 490,
    502, 502, 342, 446, 328, 489, 460, 677, 466, 446, 412, 334, 180, 334, 501,
)
KERNING = {
    '"\'': {'-cdeo': -37, '4': -8, 'A': -61, 'J': -51, 'a': -13, 'ft': 2, 'gq': -17, 'mnpr': -9, 's': -22},
    '+': {'2': -6, '7': -14},
    ',.': {'-cdegoq': -9, '0': -34, '7': -16, 'KLftu': -4, 'T': -54, 'VW': -30, 'X': 5, 'Y': -62, 'vwy': -28},
    '-4o': {'"\'': -14},
    '-BDJUo': {',.': -9},
    '-bhmnop': {'/': -3},
    '-o': {'7': -31, 'T': -17, 'ft': -6, 'vwy': -20, 'x': -19},
    '/': {'-cdeo': -62, 'A': -79, 'BDEFNP': -5, 'CGOQ': -23, 'JRS': -4, 'K': -7, 'L': -9, 'Y': 6, 'a': -72, 'ftuz': -8, 'gq': -44, 'mnpr': -17, 's': -34, 'vwy': -26},
    '0': {'1': -9},
    '1': {'1': -4, '2': 1},
    '235': {'1': -15},
    '2': {'3': -6},
    '4': {'1': -73, '7': -55},
    '6': {'1': -14},
    '7': {',.': -53, '/': -82, '1': 1},
    '8': {'1': -20},
    '9': {'1': -21},
    'A': {'"\'': -66, '-cdeo': -9, '/': 10, 'A': 11, 'CGOQ': -17, 'J': 5, 'S': -32, 'T': -69, 'Uu': -6, 'VW': -49, 'X': 2, 'Y': -65, 'Zx': 7},
    'AL': {'ft': -14},
    'AKx': {'gq': -11},
    'Agq': {'s': -2},
    'AT': {'vwy': -39},
    'BD': {'/BDEFKNPa': -2, 'A': -27, 'T': -8, 'VW': -23, 'X': -22, 'Y': -30, 'ftu': -4, 'gq': -7, 's': -11, 'vwy': -5},
    'BDF': {'CGOQ': -1},
    'CGO': {',-.Tcdeo': -4, 'A': -9, 'VW': -7, 'Xgq': -5, 'Y': -16, 'a': -2},
    'CEGOQ': {'J': 7},
    'CGOQS': {'vwy': -3},
    'E': {'-cdeos': -2, '/': 1, 'A': 9, 'VW': 4},
    'F': {',-.cdeo': -42, '/': -46, ':;': -6, 'A': -52, 'Jx': -31, 'agqvwy': -33, 'ft': -3, 'mnpr': -27, 's': -35, 'u': -22},
    'FY': {'z': -20},
    'H': {'A': 2},
    'HX': {'BDEFNP': -2},
    'I': {'H': -2},
    'JU': {'/': -16, 'A': -13, 'CGOQ': -7},
    'JNUVW': {'BDEFNP': -4},
    'K': {',./X': 4, '-cdeo': -14, 'CGOQvwy': -20, 'J': -9, 'S': -17, 's': -6},
    'KR': {'A': 15},
    'L': {'"\'': -40, ',./': 4, '?': -6, 'A': 26, 'CGOQ': -5, 'S': -2, 'T': -80, 'VW': -19, 'Y': -36, 'z': 5},
    'La': {'vwy': -11},
    'P': {',.': -24, '-VWcdeo': -13, '/': -29, 'A': -38, 'XY': -22, 'a': -3, 'gq': -8},
    'PVW': {'J': -34},
    'Pf': {'s': -7},
    'Q': {',.a': -2, '-cdeo': -4, '?': 6, 'A': -11, 'T': -6, 'VW': -15, 'X': -19, 'Y': -29, 'gq': -5},
    'R': {'-cdeo': -3, '/X': 4, 'S': 2, 'T': -1, 'VW': -9, 'Y': -22},
    'S': {',.': -7, 'BDEFNPa': -2, 'J': 2, 'T': -11, 'VW': -14, 'X': -29, 'Y': -23},
    'T': {',.': -50, '-cdeo': -71, '/': -7, '?': 11, 'A': -55, 'CGOQ': -29, 'J': -20, 'LS': -2, 'a': -34, 'ft': -8, 'gq': -60, 'i': -4, 's': -53, 'u': -31, 'x': -32, 'z': -11},
    'TY': {'mnpr': -41},
    'VW': {',.': -46, '-cdeo': -51, ':;': -25, 'A': -82, 'CGOQ': -21, 'K': -9, 'R': -2, 'Smnpr': -15, 'a': -40, 'gq': -43, 's': -38, 'u': -11, 'x': -8, 'z': -6},
    'VWY': {'/': -48},
    'VWe': {'ft': -7},
    'VWc': {'vwy': -13},
    'X': {',.A': 2, ':;': -3, 'CGOQ': -18, 'Jas': -8, 'S': -26, 'ftu': -6, 'vwy': -33},
    'Xvwy': {'-cdeo': -20},
    'Xk': {'gq': -22},
    'Y': {',.': -80, '-cdeo': -63, ':;u': -32, 'A': -86, 'BDEFNP': -11, 'CGOQs': -25, 'J': -50, 'L': -2, 'R': -3, 'S': -22, 'a': -29, 'ft': -30, 'gq': -68, 'vwy': -35, 'x': -27},
    'a': {'"\'': -19, ',.': -2, 'T': -14, 'Y': -17, 'ft': -4},
    'bhmnp': {'"\'': -21, ',.': -11, '-cdeo': -2, 'vwy': -12, 'x': -6},
    'c': {'"\'': -11, ',.x': -14, '-cdefot': -3},
    'cr': {'z': 3},
    'e': {'"\'': -22, ',.': -12, 's': -4, 'vwy': -17, 'x': -10},
    'es': {'?': -2},
    'ef': {'a': -5},
    'f': {'"\'?': 7, ',.': -26, '-cdegoq': -18, '/': -6},
    'gq': {'"\'vwy': -4, 'ij': 2},
    'i': {'j': -8},
    'k': {'-cdeo': -27, 'a': -8, 'ft': -5, 's': -13},
    'l': {'bhk': 1},
    'r': {'"\'': 14, ',.': -19, '-cdeo': -8, '?': 7, 'a': -4, 'ft': 4, 'gq': -14, 'vwy': 13},
    'rx': {'s': -3},
    's': {'"\'': -15, 'ft': -1, 's': -12, 'vwy': -25, 'x': -11},
    't': {'"\'': 2, '-cdeo': -5, 'gq': -2},
    'vwy': {',.': -28, '/': -26, 'a': -16, 'gq': -25, 's': -23, 'vwy': 4},
    'vwxy': {':;': -8},
    'x': {'-cdeo': -24},
    'z': {'/': 6},
}


def pen_origin(code):
    # Render from a known integral pen so the exported bearing includes
    # hinting and the exact horizontal offset of the first covered pixel.
    return CELL // 2 - round(ADVANCES[code - 32] * SIZE / 2000)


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
        dst = (x + pen_origin(code), y + BASELINE)
        box = draw.textbbox(dst, chr(code), font=font, anchor="ls")
        if not (x < box[0] < box[2] < x + CELL and y < box[1] < box[3] < y + CELL):
            raise ValueError(f"Font overflow at ASCII {code}")
        draw.text(dst, chr(code), font=font, fill=255, anchor="ls")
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
        output.write("};\n")
        advance = [0] * 32 + list(ADVANCES) + [0]
        bearing = [box[0] - pen_origin(i) if box[2] else 0 for i, box in enumerate(bounds)]
        pairs = [[0] * 128 for _ in range(128)]
        for left, adjustments in KERNING.items():
            for right, delta in adjustments.items():
                for a in left:
                    for b in right:
                        pairs[ord(a)][ord(b)] = delta
        for name, values in (("advance", advance), ("bearing", bearing)):
            output.write(f"static const short {name}[128] = {{" + ",".join(map(str, values)) + "};\n")
        output.write(f"static constexpr double em = {SIZE}/1000.;\n")
        output.write("static const short kern[128][128] = {\n")
        for row in pairs:
            output.write("{" + ",".join(map(str, row)) + "},\n")
        output.write("};\nstatic const unsigned char alpha[512*1024] = {\n")
        pixels = mask.tobytes()
        for start in range(0, len(pixels), 128):
            output.write(",".join(map(str, pixels[start : start + 128])) + ",\n")
        output.write("};\n")
    with (directory / "LICENSE").open("ab") as license_file:
        license_file.write(b"\n\nBarlow Semi Condensed SemiBold\n\n" + terms)

"""Prepare two-band and full-frame forward cabin renders."""

from pathlib import Path
from struct import Struct
from zlib import crc32

SOURCE = Path(__file__).resolve().parents[2] / "assets/studies/cabin/r01/forward.png"
SABLE = SOURCE.parents[2] / "sable" / "r01" / "cabin" / "forward.png"
PHOENIX = SOURCE.parents[2] / "phoenix" / "r01" / "cabin" / "forward.png"
MACE = SOURCE.parents[2] / "mace" / "r01" / "cabin" / "forward.png"
WARHAMMER = SOURCE.parents[2] / "warhammer" / "r01" / "cabin" / "forward.png"
CUTLASS = SOURCE.parents[2] / "cutlass" / "r01" / "cabin" / "forward.png"
BATTLEAXE = SOURCE.parents[2] / "battleaxe" / "r01" / "cabin" / "forward.png"
CLAYMORE = SOURCE.parents[2] / "claymore" / "r01" / "cabin" / "forward.png"
FULL_PACKS = {
    "LabPhoenixCabin.pack": PHOENIX,
    "LabMaceCabin.pack": MACE,
    "LabWarhammerCabin.pack": WARHAMMER,
}
HEADER = Struct("<4s5I")
WIDTH, HEIGHT, ABOVE, BELOW = 2880, 2160, 216, 1404

# Pillars and hoops cross the middle of these cockpits, so two bands cannot hold
# them. Each opening is traced from the original layout in its 640 by 480 frame.
# Openings that leave the frame continue a little past its edge.
WINDOWS = {
    CUTLASS: (
        ((127, -8), (146, 15), (509, 15), (531, -8)),
        ((112, 108), (239, 329), (397, 329), (533, 108)),
        ((-8, 182), (-8, 347), (178, 395), (217, 346), (40, 115)),
        ((648, 174), (648, 349), (465, 395), (420, 346), (604, 115)),
    ),
    BATTLEAXE: (
        ((-8, -8), (-8, 123), (39, 46), (103, 3), (534, 3), (607, 46), (648, 113), (648, -8)),
        ((123, 85), (169, 304), (469, 304), (514, 85)),
        ((64, 125), (-1, 260), (95, 422), (128, 347)),
        ((582, 127), (517, 347), (548, 422), (646, 259)),
        (
            *((126, 474), (135, 488), (150, 488), (191, 412), (450, 412), (492, 488), (506, 488)),
            *((516, 474), (484, 377), (458, 354), (181, 354), (159, 376)),
        ),
    ),
    CLAYMORE: (
        (
            *((119, -8), (174, 206), (186, 258), (202, 318), (205, 338), (276, 338), (278, 336)),
            *((365, 336), (368, 338), (444, 338), (448, 318), (483, 200), (550, -8)),
        ),
        ((-8, 201), (34, 253), (78, 303), (107, 353), (-8, 381)),
        ((648, 225), (575, 304), (547, 353), (648, 377)),
    ),
    PHOENIX: (
        (
            *((-8, 78), (-8, 415), (170, 466), (195, 431), (211, 412), (231, 391), (248, 377), (269, 364)),
            *((291, 357), (314, 354), (341, 357), (362, 365), (383, 377), (401, 392), (421, 413), (438, 433)),
            *((462, 467), (648, 413), (648, 93), (573, 48), (490, 11), (419, -8), (193, -8), (131, 9), (49, 44)),
        ),
        (
            *((182, 472), (263, 453), (278, 446), (292, 430), (336, 430), (350, 446), (365, 453), (450, 473)),
            *((416, 431), (398, 412), (381, 397), (361, 385), (342, 379), (317, 375), (292, 377), (271, 385)),
            *((251, 397), (234, 411), (216, 430)),
        ),
    ),
    MACE: (
        ((96, 20), (278, 345), (361, 344), (544, 19)),
        ((42, 51), (-8, 205), (-8, 334), (114, 368), (138, 377), (155, 403), (240, 401), (260, 364)),
        ((602, 53), (383, 364), (403, 401), (490, 403), (506, 376), (533, 368), (648, 336), (648, 196)),
    ),
    WARHAMMER: (
        ((599, 25), (53, 30), (170, 369), (194, 369), (213, 353), (436, 353), (453, 369), (476, 369)),
        ((-8, 114), (-8, 416), (76, 396), (79, 395)),
        ((648, 143), (564, 394), (648, 414)),
    ),
}
# Allow this much, in original pixels, for bevels and rounded traces.
MARGIN = 4


def inspect(path, layout=None):
    """Check a pillared cockpit against its traced openings and return its image."""
    from PIL import Image, ImageChops, ImageDraw

    with Image.open(path, formats=["PNG"]) as source:
        if source.mode != "RGBA" or source.size != (WIDTH, HEIGHT) or source.is_animated:
            raise ValueError("The cabin requires a static 2880 by 2160 RGBA render")
        image = source.copy()
    scale = WIDTH / 640
    glass = Image.new("L", image.size)
    edge = Image.new("L", image.size)
    for opening in WINDOWS[layout or path]:
        points = [(x * scale, y * scale) for x, y in opening]
        ImageDraw.Draw(glass).polygon(points, fill=255)
        # A line over each edge covers the margin on both sides of it.
        ImageDraw.Draw(edge).line([*points, points[0]], fill=255, width=round(2 * MARGIN * scale))
        for x, y in points:
            r = MARGIN * scale
            ImageDraw.Draw(edge).ellipse((x - r, y - r, x + r, y + r), fill=255)
    alpha = image.getchannel("A")
    clear = ImageChops.subtract(glass, edge)
    if ImageChops.multiply(alpha, clear).getbbox() is not None:
        raise ValueError("The cabin intrudes on an open window")
    solid = ImageChops.invert(ImageChops.lighter(glass, edge))
    if ImageChops.multiply(ImageChops.invert(alpha), solid).getbbox() is not None:
        raise ValueError("The cabin has a gap in its frame")
    return image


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


def pack_full(path, layout=None):
    """CAB2 stores a single top-down RGBA image, with no omitted rows."""
    pixels = inspect(Path(path), layout).tobytes()
    return HEADER.pack(b"CAB2", WIDTH, HEIGHT, 0, HEIGHT, crc32(pixels)) + pixels

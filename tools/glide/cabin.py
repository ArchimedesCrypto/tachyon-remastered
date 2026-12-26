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
POSEIDON = SOURCE.parents[2] / "poseidon" / "r01" / "cabin" / "forward.png"
PEGASUS = SOURCE.parents[2] / "pegasus" / "r01" / "cabin" / "forward.png"
ARCHANGEL = SOURCE.parents[2] / "archangel" / "r01" / "cabin" / "forward.png"
FULL_PACKS = {
    "LabPhoenixCabin.pack": PHOENIX,
    "LabMaceCabin.pack": MACE,
    "LabWarhammerCabin.pack": WARHAMMER,
    "LabPoseidonCabin.pack": POSEIDON,
    "LabPegasusCabin.pack": PEGASUS,
    "LabArchangelCabin.pack": ARCHANGEL,
    "LabCutlassCabin.pack": CUTLASS,
    "LabBattleaxeCabin.pack": BATTLEAXE,
    "LabClaymoreCabin.pack": CLAYMORE,
}
HEADER = Struct("<4s5I")
WIDTH, HEIGHT, ABOVE, BELOW = 2880, 2160, 216, 1404
WIDE_WIDTH = 3840


def wide(path):
    """The 16:9 render kept beside a centered one."""
    return path.parent / "wide" / path.name


# Optional 3840 by 2160 cockpits. Every ship is already listed, here and in
# pillars.h, so a new wide/forward.png needs no further registration.
WIDE_PACKS = {"LabCabinWide.pack": wide(SOURCE), "LabSableCabinWide.pack": wide(SABLE)}
WIDE_FULL_PACKS = {name.replace(".pack", "Wide.pack"): wide(path) for name, path in FULL_PACKS.items()}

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
    POSEIDON: (
        (
            *((-8, 25), (4, 17), (51, -8), (92, -8), (137, 9), (233, 46), (424, 46), (520, 9), (570, -8), (612, -8)),
            *((648, 12), (648, 488), (464, 488), (405, 397), (391, 380), (381, 372), (372, 366), (362, 362)),
            *((353, 358), (343, 356), (334, 355), (314, 355), (305, 356), (295, 358), (286, 362), (276, 366)),
            *((267, 372), (257, 380), (243, 397), (184, 488), (-8, 488)),
        ),
    ),
    PEGASUS: (
        (
            *((-8, 179), (13, 149), (42, 117), (75, 94), (95, 82), (118, 74), (158, 65), (180, 62), (206, 60)),
            *((231, 60), (239, 54), (223, -8), (431, -8), (413, 54), (421, 60), (447, 60), (472, 62), (494, 65)),
            *((534, 74), (557, 82), (578, 94), (610, 117), (640, 149), (648, 163), (648, 488), (535, 488)),
            *((527, 465), (507, 429), (491, 408), (473, 389), (456, 376), (436, 363), (412, 352), (387, 344)),
            *((365, 340), (325, 337), (284, 340), (263, 344), (238, 352), (214, 363), (193, 376), (177, 389)),
            *((159, 408), (143, 429), (123, 465), (114, 488), (-8, 488)),
        ),
        (
            *((154, 488), (166, 454), (180, 428), (193, 409), (208, 392), (229, 378), (247, 368), (268, 359)),
            *((288, 354), (324, 349), (361, 354), (381, 359), (402, 368), (420, 378), (441, 392), (456, 409)),
            *((469, 428), (483, 454), (495, 488), (404, 488), (392, 466), (382, 454), (373, 444), (363, 437)),
            *((353, 432), (343, 429), (324, 427), (304, 429), (294, 432), (284, 437), (275, 444), (265, 454)),
            *((255, 466), (243, 488)),
        ),
    ),
    ARCHANGEL: (
        (
            *((136, -8), (111, 8), (71, 51), (42, 101), (21, 157), (7, 215), (-2, 275), (-8, 335), (-8, 391)),
            *((146, 410), (257, 425), (260, 407), (266, 384), (275, 364), (289, 350), (304, 344), (317, 343)),
            *((330, 344), (345, 350), (360, 364), (370, 384), (376, 407), (380, 425), (492, 410), (648, 391)),
            *((645, 333), (638, 274), (627, 214), (611, 156), (589, 101), (557, 50), (515, 8), (490, -8)),
            *((366, -8), (314, 48), (263, -8)),
        ),
        ((-8, -8), (-8, 64), (30, 11), (51, -8)),
        ((648, -8), (577, -8), (597, 11), (639, 66), (648, 81)),
    ),
}
# Allow this much, in original pixels, for bevels and rounded traces.
MARGIN = 4


def read(path, width=WIDTH):
    from PIL import Image

    with Image.open(path, formats=["PNG"]) as source:
        if source.mode != "RGBA" or source.size != (width, HEIGHT) or source.is_animated:
            raise ValueError(f"The cabin requires a static {width} by 2160 RGBA render")
        return source.copy()


def inspect(path, layout=None):
    """Check a pillared cockpit against its traced openings and return its image."""
    image = read(path)
    check_openings(image, layout or path)
    return image


def check_openings(image, layout):
    from PIL import Image, ImageChops, ImageDraw

    scale = WIDTH / 640
    glass = Image.new("L", image.size)
    edge = Image.new("L", image.size)
    for opening in WINDOWS[layout]:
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


def bands(path, magic, width):
    image = read(path, width)
    # Reject a nontransparent flight window, including stray lighting or denoise data.
    alpha = image.getchannel("A")
    if alpha.crop((0, ABOVE, width, BELOW)).getbbox() is not None:
        raise ValueError("The cabin intrudes on the flight window")
    roof = image.crop((0, 0, width, ABOVE))
    deck = image.crop((0, BELOW, width, HEIGHT))
    for band in [roof, deck]:
        if band.getchannel("A").getextrema() != (0, 255):
            raise ValueError("The cabin band needs opaque and transparent areas")
    pixels = roof.tobytes() + deck.tobytes()
    return HEADER.pack(magic, width, HEIGHT, ABOVE, BELOW, crc32(pixels)) + pixels


def pack(path=SOURCE):
    return bands(path, b"CAB1", WIDTH)


def pack_wide(path=WIDE_PACKS["LabCabinWide.pack"]):
    """CAB3 keeps the rows of CAB1 across all 3840 columns."""
    return bands(path, b"CAB3", WIDE_WIDTH)


def pack_full(path, layout=None):
    """CAB2 stores a single top-down RGBA image, with no omitted rows."""
    pixels = inspect(Path(path), layout).tobytes()
    return HEADER.pack(b"CAB2", WIDTH, HEIGHT, 0, HEIGHT, crc32(pixels)) + pixels


def pack_wide_full(path, layout=None):
    """CAB4 is the 3840 by 2160 counterpart of CAB2.

    The original layout only traces the centered 2880 columns. Check those against
    it, so both images keep their pillars at the same place on screen.
    """
    path = Path(path)
    image = read(path, WIDE_WIDTH)
    left = (WIDE_WIDTH - WIDTH) // 2
    check_openings(image.crop((left, 0, left + WIDTH, HEIGHT)), layout or path.parents[1] / path.name)
    pixels = image.tobytes()
    return HEADER.pack(b"CAB4", WIDE_WIDTH, HEIGHT, 0, HEIGHT, crc32(pixels)) + pixels


def wide_names():
    """Packets whose render exists. Ships without one keep the centered cockpit."""
    return tuple(name for name, path in {**WIDE_PACKS, **WIDE_FULL_PACKS}.items() if path.is_file())


def pack_named(name):
    if name in WIDE_PACKS:
        return pack_wide(WIDE_PACKS[name])
    return pack_wide_full(WIDE_FULL_PACKS[name])

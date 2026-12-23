"""Encode only the project's independently rendered equipment studies for a local lab."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import struct
import zlib

from tools.studio.contract import check, png_size

ASSETS = Path(__file__).resolve().parents[2] / "assets"
HEADER = struct.Struct("<4sI")
ENTRY = struct.Struct("<IQIHHBBBBhhHHHHI")
MAX_PIXELS = 4_194_304
MAX_FILE = 32 * 1024 * 1024


@dataclass(frozen=True)
class Plate:
    slot: int
    tag: int
    palette: int
    source_size: tuple[int, int]
    texture_format: int
    region: tuple[int, int, int, int]
    size: tuple[int, int]
    path: str
    moves: bool = False


KITE = Plate(
    1,
    0xC566E3E5379A546E,
    0,
    (256, 256),
    11,
    (176, 50, 156, 239),
    (780, 1195),
    "studies/kite/r01/loadout.png",
)
STUDIES = {"kite": (KITE,)}


def rgba(path, size):
    try:
        from PIL import Image
    except ImportError as exc:
        raise ValueError("Decoding study PNG files requires Pillow") from exc
    check(0 < path.stat().st_size <= MAX_FILE, "Unexpected PNG size")
    data = path.read_bytes()
    check(png_size(data, 4096) == size, "Unexpected study dimensions")
    with Image.open(BytesIO(data), formats=["PNG"]) as image:
        check(image.mode == "RGBA" and image.size == size, "Expected an RGBA plate")
        return image.tobytes()


def pack(plates):
    check(1 <= len(plates) <= 32, "Expected 1 to 32 plates")
    ids = set()
    matches = set()
    data = bytearray(HEADER.pack(b"PLT1", len(plates)))
    for plate in plates:
        check(plate.slot not in ids and plate.tag not in matches, "Duplicate plate")
        ids.add(plate.slot)
        matches.add(plate.tag)
        width, height = plate.size
        check(
            0 < width <= 4096 and 0 < height <= 4096 and width * height <= MAX_PIXELS,
            "Outside plate size budget",
        )
        check(len(data) + ENTRY.size + width * height * 4 <= MAX_FILE, "Plate pack is too large")
        path = (ASSETS / plate.path).resolve()
        check(path.is_relative_to(ASSETS.resolve()), "Plate outside project assets")
        pixels = rgba(path, plate.size)
        check(len(pixels) == width * height * 4, "Incomplete plate")
        # This profile permits only a conventional alpha-blended two-triangle interface image.
        data.extend(
            ENTRY.pack(
                plate.slot,
                plate.tag,
                plate.palette,
                *plate.source_size,
                plate.texture_format,
                2,
                3,
                int(plate.moves),
                *plate.region,
                width,
                height,
                zlib.crc32(pixels),
            )
        )
        data.extend(pixels)
    return bytes(data)

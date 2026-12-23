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
    surface: bool = False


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


def panel(slot, tag, name, source, size):
    return Plate(
        slot,
        tag,
        0x4D118319,
        source,
        5,
        (0, 0, 0, 0),
        size,
        f"studies/surfaces/r01/{name}.png",
        surface=True,
    )


PANELS = (
    panel(11, 0xF999D9DE015F294D, "lagoon", (128, 256), (512, 1024)),
    panel(12, 0x6B2D59C002CDDCB9, "ceramic", (256, 128), (1024, 512)),
    panel(13, 0xEB6837404713FDAA, "copper", (64, 32), (1024, 512)),
)
STUDIES = {"kite": (KITE,), "panels": (KITE, *PANELS)}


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
    data = bytearray(HEADER.pack(b"PLT2", len(plates)))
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
        if plate.surface:
            check(
                not plate.moves
                and not any(plate.region)
                and plate.texture_format == 5
                and plate.palette,
                "Invalid surface binding",
            )
            check(min(pixels[3::4]) == 255, "Expected an opaque surface")
        data.extend(
            ENTRY.pack(
                plate.slot,
                plate.tag,
                plate.palette,
                *plate.source_size,
                plate.texture_format,
                2,
                1 if plate.surface else 3,
                int(plate.moves),
                *plate.region,
                width,
                height,
                zlib.crc32(pixels),
            )
        )
        data.extend(pixels)
    return bytes(data)

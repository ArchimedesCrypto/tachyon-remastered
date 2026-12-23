"""Encode only the project's independently rendered equipment studies for a local lab."""

import csv
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import re
import struct
import zlib

from tools.studio.contract import check, png_size

ASSETS = Path(__file__).resolve().parents[2] / "assets"
HEADER = struct.Struct("<4sI")
ENTRY = struct.Struct("<IQIHHBBBBhhHHHHI")
ALIAS = struct.Struct("<IQIHH")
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
    aliases: tuple[tuple[int, int, int, int], ...] = ()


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


SABLE = Plate(
    2,
    0xEA43FCB9F8FB4483,
    0,
    (128, 256),
    11,
    (176, 50, 122, 240),
    (610, 1200),
    "studies/sable/r01/loadout.png",
)


SHIPYARD = (
    Plate(
        3,
        0x7D84D8571C07A525,
        0,
        (128, 128),
        11,
        (30, 60, 98, 75),
        (490, 375),
        "studies/sable/r01/catalog.png",
    ),
    Plate(
        4,
        0x5FF0FB99306AC60C,
        0,
        (256, 256),
        11,
        (24, 165, 256, 256),
        (1280, 1280),
        "studies/sable/r01/plan.png",
    ),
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
STUDIES = {"kite": (KITE,), "panels": (KITE, *PANELS), "enamel": (KITE, SABLE)}
FINISHES = {
    "lagoon": (512, 1024),
    "ceramic": (1024, 512),
    "copper": (1024, 512),
    "ivory": (512, 512),
    "rail": (512, 512),
    "ink": (512, 512),
    "glass": (512, 512),
}


def bindings(path):
    table = {name: [] for name in FINISHES}
    seen = set()
    with path.open("r", encoding="ascii", newline="") as inp:
        rows = csv.DictReader(inp)
        check(
            rows.fieldnames == ["finish", "material", "width", "height", "palettes"],
            "Unknown surface table",
        )
        for row in rows:
            check(
                None not in row and None not in row.values() and row["finish"] in table,
                "Invalid surface record",
            )
            check(re.fullmatch("[0-9a-f]{16}", row["material"]), "Invalid tag")
            tag = int(row["material"], 16)
            width, height = int(row["width"]), int(row["height"])
            check(
                all(n in (1, 2, 4, 8, 16, 32, 64, 128, 256) for n in (width, height)),
                "Invalid surface size",
            )
            for code in row["palettes"].split(","):
                check(re.fullmatch("[0-9a-f]{8}", code), "Invalid palette")
                palette = int(code, 16)
                check(tag and palette and (tag, palette) not in seen, "Empty or repeated binding")
                seen.add((tag, palette))
                table[row["finish"]].append((tag, palette, width, height))
    records = []
    for slot, (name, keys) in enumerate(table.items(), 21):
        if not keys:
            continue
        tag, palette, width, height = keys[0]
        records.append(
            Plate(
                slot,
                tag,
                palette,
                (width, height),
                5,
                (0, 0, 0, 0),
                FINISHES[name],
                f"studies/surfaces/r02/{name}.png",
                surface=True,
                aliases=tuple(keys[1:]),
            )
        )
    check(records, "Empty surface binding set")
    return tuple(records)


def study(name):
    check(name in STUDIES, "Unknown visual study")
    result = STUDIES[name]
    if name == "enamel":
        result += bindings(ASSETS.parent / "art/surface-bindings.csv") + SHIPYARD
    return result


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
    aliases = []
    magic = b"PLT3" if any(p.aliases for p in plates) else b"PLT2"
    data = bytearray(HEADER.pack(magic, len(plates)))
    for plate in plates:
        check(plate.slot not in ids and (plate.tag, plate.palette) not in matches, "Duplicate plate")
        ids.add(plate.slot)
        matches.add((plate.tag, plate.palette))
        for tag, palette, w, h in plate.aliases:
            check(
                plate.surface
                and tag
                and palette
                and 0 < w <= 256
                and 0 < h <= 256
                and (tag, palette) not in matches,
                "Invalid surface alias",
            )
            matches.add((tag, palette))
            aliases.append(ALIAS.pack(plate.slot, tag, palette, w, h))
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
    if aliases:
        check(
            len(aliases) <= 256 and len(data) + 4 + ALIAS.size * len(aliases) <= MAX_FILE,
            "Too many bindings",
        )
        data.extend(struct.pack("<I", len(aliases)))
        data.extend(b"".join(aliases))
    return bytes(data)

"""ICN1 UI plates in the checked-in retail key tables' one-based slot order."""

from io import BytesIO
from pathlib import Path
import re
from struct import Struct
from zlib import crc32

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "assets/studies"
FILENAME = "LabIcons.pack"
# Little-endian magic, count, table CRC. Each tag/slot/pixel CRC record is
# followed (in table order) by its tightly packed, top-down RGBA8 payload.
HEADER = Struct("<4sII")
ENTRY = Struct("<QII")


def slots():
    for header, folder, count in (
        ("icon", "icons", 54), ("wire", "wireframes", 11),
        ("wingmen", "wingmen", 22), ("cargo", "cargo_icons", 35),
    ):
        source = (HERE / f"{header}_keys.h").read_text("ascii")
        rows = re.findall(r'\{"(\w+)", (?:Category::\w+, (32|64), 32, )?0x([0-9a-f]{16})ULL\}', source)
        if len(rows) != count:
            raise ValueError(f"Unexpected {header} key table")
        for stem, width, tag in rows:
            name = stem.lower() if header == "wingmen" else stem
            size = (4 * int(width), 128) if header == "icon" else (512, 512)
            yield Path(folder, "r01", name + ".png"), int(tag, 16), size


SLOTS = tuple(slots())
MAX_BYTES = HEADER.size + sum(ENTRY.size + w*h*4 for _, _, (w, h) in SLOTS)


def pack(root=ROOT):
    from PIL import Image

    available = [(slot, root / path, tag, size)
                 for slot, (path, tag, size) in enumerate(SLOTS, 1) if (root / path).is_file()]
    table = bytearray()
    packet = BytesIO()
    packet.seek(HEADER.size + ENTRY.size * len(available))
    for slot, path, tag, size in available:
        with Image.open(path, formats=["PNG"]) as image:
            if image.mode != "RGBA" or image.size != size or image.is_animated:
                raise ValueError(f"Expected a static {size} RGBA plate for {path.name}")
            pixels = image.tobytes()
        table.extend(ENTRY.pack(tag, slot, crc32(pixels)))
        packet.write(pixels)
    packet.seek(0)
    packet.write(HEADER.pack(b"ICN1", len(available), crc32(table)))
    packet.write(table)
    return packet.getvalue()

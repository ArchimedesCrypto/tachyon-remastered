"""Shared ICN1, ENC1 and MED1 tagged plate serialization."""

from io import BytesIO
from pathlib import Path
import re
from struct import Struct
from zlib import crc32

# Little-endian magic, count, table CRC. Each tag/slot/pixel CRC record is
# followed (in table order) by its tightly packed, top-down RGBA8 payload.
HEADER = Struct("<4sII")
ENTRY = Struct("<QII")


def misc_keys():
    """The last misc plate is the ICN1 helmet portrait. MED1 owns the rest."""
    source = Path(__file__).with_name("misc_2d_keys.h").read_text("ascii")
    rows = re.findall(r'\{"(\w+)", 0x([0-9a-f]{16})ULL\}', source)
    if len(rows) != 16 or rows[-1][0] != "CL1B":
        raise ValueError("Unexpected misc_2d key table")
    return {stem: int(tag, 16) for stem, tag in rows}


def pack(root, slots, magic, *, modes=("RGBA",), resize_from=None, crops=None):
    from PIL import Image

    available = [(slot, root / path, tag, size)
                 for slot, (path, tag, size) in enumerate(slots, 1) if (root / path).is_file()]
    table = bytearray()
    packet = BytesIO()
    packet.seek(HEADER.size + ENTRY.size * len(available))
    for slot, path, tag, size in available:
        with Image.open(path, formats=["PNG"]) as image:
            source = resize_from.get(size, size) if resize_from else size
            if image.mode not in modes or image.size != source or image.is_animated:
                raise ValueError(f"Expected a static {source} {'/'.join(modes)} plate for {path.name}")
            if crops and path.stem in crops:
                image = image.crop(crops[path.stem])
            if image.size != size:
                image = image.resize(size, Image.Resampling.LANCZOS)
            pixels = image.tobytes() if image.mode == "RGBA" else image.convert("RGBA").tobytes()
        table.extend(ENTRY.pack(tag, slot, crc32(pixels)))
        packet.write(pixels)
    packet.seek(0)
    packet.write(HEADER.pack(magic, len(available), crc32(table)))
    packet.write(table)
    return packet.getvalue()

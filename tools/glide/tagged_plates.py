"""Shared ICN1 and ENC1 tagged plate serialization."""

from io import BytesIO
from struct import Struct
from zlib import crc32

# Little-endian magic, count, table CRC. Each tag/slot/pixel CRC record is
# followed (in table order) by its tightly packed, top-down RGBA8 payload.
HEADER = Struct("<4sII")
ENTRY = Struct("<QII")


def pack(root, slots, magic, *, modes=("RGBA",)):
    from PIL import Image

    available = [(slot, root / path, tag, size)
                 for slot, (path, tag, size) in enumerate(slots, 1) if (root / path).is_file()]
    table = bytearray()
    packet = BytesIO()
    packet.seek(HEADER.size + ENTRY.size * len(available))
    for slot, path, tag, size in available:
        with Image.open(path, formats=["PNG"]) as image:
            if image.mode not in modes or image.size != size or image.is_animated:
                raise ValueError(f"Expected a static {size} {'/'.join(modes)} plate for {path.name}")
            pixels = image.tobytes() if image.mode == "RGBA" else image.convert("RGBA").tobytes()
        table.extend(ENTRY.pack(tag, slot, crc32(pixels)))
        packet.write(pixels)
    packet.seek(0)
    packet.write(HEADER.pack(magic, len(available), crc32(table)))
    packet.write(table)
    return packet.getvalue()

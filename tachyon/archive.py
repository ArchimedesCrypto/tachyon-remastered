"""Read only the directory, resource metadata and sector type tables used for planning.

The game owns payloads. This module has no extraction, writing or loading interface.
Community field interpretations, versions and known exceptions are in docs/research.md.
"""

from collections import Counter
from dataclasses import dataclass
from struct import Struct
from typing import BinaryIO


class FormatError(ValueError):
    """An unsupported or inconsistent layout cannot be used as evidence."""


def label(raw: bytes) -> str:
    return raw.partition(b"\0")[0].decode("ascii").strip().upper()


@dataclass(frozen=True)
class Region:
    stream: BinaryIO
    name: str
    offset: int
    size: int

    def require(self, relative: int, size: int) -> None:
        if relative < 0 or size < 0 or relative + size > self.size:
            raise FormatError(f"{self.name}: range {relative}+{size} exceeds {self.size} bytes")

    def read(self, relative: int, size: int) -> bytes:
        self.require(relative, size)
        self.stream.seek(self.offset + relative)
        data = self.stream.read(size)
        if len(data) != size:
            raise FormatError(f"{self.name}: short read at {relative}")
        return data

    def fields(self, relative: int, layout: str) -> tuple:
        parser = Struct("<" + layout)
        return parser.unpack(self.read(relative, parser.size))


def directory(source: Region) -> tuple[int, dict[str, Region]]:
    _, signature, count, stride, table = source.fields(0, "I4sIII")
    if signature != b"PFF3" or stride not in (32, 36) or table < 20 or not count:
        raise FormatError(f"{source.name}: expected a PFF3 directory with 32 or 36 byte entries")
    source.require(table, count * stride)
    entries = {}
    for i in range(count):
        flag, start, size, _, raw = source.fields(table + i * stride, "IIII16s")
        if flag == 1:
            continue
        key = label(raw)
        if key == "<DEAD SPACE>":
            continue
        if flag or not key or key in entries or start < 20 or start + size > table:
            raise FormatError(f"{source.name}: invalid or duplicate entry #{i} ({key!r})")
        # Archive labels are identifiers, never paths on the host filesystem.
        entries[key] = Region(source.stream, key, source.offset + start, size)
    if not entries:
        raise FormatError(f"{source.name}: no live entries")
    return stride, entries


def sector(entry: Region) -> tuple[set[str], int]:
    magic, width, count, offset, entities = entry.fields(4, "4s4I")
    if magic != b"SPD\x01" or width != 36 or (count and offset < 24):
        raise FormatError(f"{entry.name}: unsupported sector header")
    entry.require(offset, count * width)
    types = {label(entry.read(offset + i * width, 32)) for i in range(count)}
    types.discard("")
    return types, entities


def image_size(entry: Region) -> tuple[int, int] | None:
    if entry.read(0, 4) != b"\x0a\x05\x01\x08":
        return None
    left, top, right, bottom = entry.fields(4, "4H")
    if left > right or top > bottom:
        raise FormatError(f"{entry.name}: invalid PCX dimensions")
    return right - left + 1, bottom - top + 1


def lod_counts(entry: Region, directory_offset: int, levels: int) -> list[dict]:
    """Count records only. Do not interpret geometry, sockets or distances."""
    entry.require(directory_offset, levels * 8)
    rows = []
    for index in range(levels):
        _, block = entry.fields(directory_offset + index * 8, "II")
        _, parts, start = entry.fields(block, "III")
        if not parts or start != 12:
            raise FormatError(f"{entry.name}: unsupported detail block {index}")
        entry.require(block + start, parts * 44)
        vertices = triangles = hardpoints = 0
        for part in range(parts):
            model, stride = entry.fields(block + start + part * 44, "I16xI")
            entry.require(model, 92)
            tag, version = entry.fields(model, "4sI")
            if (stride, tag, version) != (44, b"3DO1", 0x101):
                raise FormatError(f"{entry.name}: unknown embedded model at level {index}")
            v, t, _, _, h = entry.fields(model + 48, "5I")
            vertices += v
            triangles += t
            hardpoints += h
        rows.append(dict(parts=parts, vertices=vertices, triangles=triangles, hardpoints=hardpoints))
    return rows


def textures(entry: Region, offset: int) -> Counter:
    """Count the longest side in pixels. Seek across all pixel and palette data."""
    sizes = Counter()
    if not offset:
        return sizes
    if offset < 96:
        raise FormatError(f"{entry.name}: texture directory overlaps the header")
    (count,) = entry.fields(offset, "I")
    offset += 4
    entry.require(offset, count * 28)
    for _ in range(count):
        palette, _, width, height, size = entry.fields(offset + 12, "HHIII")
        if palette not in (0, 0x100) or not width or not height:
            raise FormatError(f"{entry.name}: unsupported embedded texture at {offset}")
        offset += 28 + size + (768 if palette else 0)
        entry.require(offset, 0)
        sizes[max(width, height)] += 1
    return sizes


def package(entry: Region, *, detail: bool = False) -> tuple[dict, Counter]:
    magic, version, flags, levels, lod, tex, length = entry.fields(0, "4sI32xII8xIII")
    if magic != b"3DPK" or version not in (0x2002, 0x2003) or length != entry.size:
        raise FormatError(f"{entry.name}: unsupported 3DPK header or length")
    if not 1 <= levels <= 6 or lod < 68:
        raise FormatError(f"{entry.name}: invalid level-of-detail directory")
    entry.require(lod, levels * 8)
    stats = {"version": hex(version), "levels": levels}
    if version == 0x2002:
        # This older layout occurs in this copy. Do not assume v2003 payload semantics.
        return stats, Counter()

    entry.require(0, 96)
    if lod < 96:
        raise FormatError(f"{entry.name}: overlapping level directory")
    for flag, field, position in ((1, "collision", 72), (4, "animation", 76)):
        (pointer,) = entry.fields(position, "I")
        if bool(pointer) != bool(flags & flag):
            raise FormatError(f"{entry.name}: inconsistent {field} presence")
        if pointer:
            entry.require(pointer, 1)
        stats[field] = bool(pointer)
    sizes = textures(entry, tex)
    stats.update(texture_records=sum(sizes.values()), largest_texture_side=max(sizes, default=0))
    if detail:
        stats["detail"] = lod_counts(entry, lod, levels)
    return stats, sizes

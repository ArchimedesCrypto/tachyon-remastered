"""Compute an in-memory view of an installed archive for a fixed diagnostic slot.

These plans carry the newly authored data and small directory corrections only.
The host scan never needs to copy a game entry into the plan.
"""

from dataclasses import dataclass
from struct import pack
import zlib

from tachyon.archive import FormatError, Region, directory, image_size, label
from .markers import PLATES, plate


@dataclass(frozen=True)
class Span:
    """One range of a read. Source offsets point into the unchanged installation."""

    size: int
    source: int | None = None
    data: bytes = b""


@dataclass(frozen=True)
class Change:
    """Replace a metadata field or insert authored data before the directory."""

    position: int
    remove: int
    data: bytes


@dataclass(frozen=True)
class Layout:
    base_size: int
    changes: tuple[Change, ...]

    def __post_init__(self):
        if not 0 < self.base_size < 2**31:
            raise FormatError("The test requires a positive, signed 32-bit file size")
        end = 0
        for change in self.changes:
            if not (
                end <= change.position <= self.base_size
                and 0 <= change.remove <= self.base_size - change.position
                and isinstance(change.data, bytes)
                and change.data
            ):
                raise FormatError("Invalid or overlapping change")
            end = change.position + change.remove
        if not 0 < self.size < 2**31:
            raise FormatError("The projected archive would exceed the test size limit")

    @property
    def size(self):
        return self.base_size + sum(len(c.data) - c.remove for c in self.changes)

    def spans(self, start, count):
        """Split a virtual read into existing ranges and new bytes. Do not perform I/O."""
        if start < 0 or count < 0:
            raise ValueError("Negative read offset or size")
        end = min(start + count, self.size)
        if start >= end:
            return
        source = virtual = 0
        for change in self.changes:
            limit = virtual + (change.position - source)
            left, right = max(start, virtual), min(end, limit)
            if right > left:
                yield Span(right - left, source + left - virtual)
            if end <= limit:
                return
            virtual = limit
            limit += len(change.data)
            left, right = max(start, virtual), min(end, limit)
            if right > left:
                yield Span(right - left, data=change.data[left - virtual : right - virtual])
            if end <= limit:
                return
            source = change.position + change.remove
            virtual = limit
        left = max(start, virtual)
        if end > left:
            yield Span(end - left, source + left - virtual)


def plate_layout(archive: Region, slot: str) -> Layout:
    """Preserve every other entry and all original payload ranges for this run."""
    if slot not in PLATES:
        raise FormatError("Unknown visual marker")
    name, side = PLATES[slot]
    stride, entries = directory(archive)
    header, _, count, _, table = archive.fields(0, "I4sIII")
    if header != 20 or stride != 36 or archive.offset:
        raise FormatError("Expected a complete PFF3 file with 36-byte records")
    if name not in entries or image_size(entries[name]) != (side, side):
        raise FormatError(f"{name}: incorrect or missing reference dimensions")
    for i in range(count):
        row = table + i * stride
        flag, raw = archive.fields(row, "I12x16s")
        if not flag and label(raw) == name:
            break
    else:
        raise FormatError(f"{name}: missing directory row")
    return _visual_layout(archive.size, table, row, plate(side))


def _visual_layout(size, table, row, artwork):
    if not 20 <= table <= row <= size - 36 or not 0 < len(artwork) <= 8 * 1024 * 1024:
        raise FormatError("Invalid directory location or diagnostic size")
    # The table moves by the size of the marker. Directory offsets for every
    # unmodified record still refer to the original, unchanged byte locations.
    return Layout(
        size,
        (
            Change(16, 4, pack("<I", table + len(artwork))),
            Change(table, 0, artwork),
            Change(row + 4, 8, pack("<II", table, len(artwork))),
            Change(row + 32, 4, pack("<I", zlib.crc32(artwork))),
        ),
    )

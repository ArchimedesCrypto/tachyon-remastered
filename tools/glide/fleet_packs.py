"""Build and check bundled flyable SHP1 packets."""

import argparse
from pathlib import Path
import zlib

from tools.studio import library
from tools.studio.contract import check
from . import model

# Kite and Sable retain their separate revision selectors and filenames.
HULL_FILES = {study: f"Lab{study.title()}Hull.pack" for study in library.FLYABLE
              if study not in ("kite", "sable")}

# The reader caps decoded RGBA plus geometry at 32 MiB. Keep the heavy
# fighters' existing 512 px wear maps and reduce just their red paint.
METAL_MAPS = ("Freight enamel MR", "Rolled alloy MR", "Rescue enamel MR")
HALF_SIZE = {
    "cutlass": METAL_MAPS,
    "mace": METAL_MAPS,
    "claymore": ("Vermilion base",),
    "warhammer": ("Vermilion base",),
}


def verify(packet, spec, stats):
    """Cross-check the writer's output against the audited GLBs, including both LODs."""
    data = memoryview(packet)
    offset = 0

    def read(layout):
        nonlocal offset
        check(offset + layout.size <= len(data), "Truncated SHP1 packet")
        values = layout.unpack_from(data, offset)
        offset += layout.size
        return values

    magic, length, crc = read(model.HEADER)
    check(magic == b"SHP1" and length == len(data) - offset <= model.MAX_PAYLOAD, "Invalid SHP1 header")
    check(zlib.crc32(data[offset:]) == crc, "SHP1 checksum mismatch")
    maps, threshold = read(model.META)
    check(threshold == spec["levels"][0]["min_height_px"], "Wrong SHP1 level threshold")
    textures = stats["near"]["textures"]
    check(0 < maps == len(textures) <= model.MAX_MAPS, "Wrong SHP1 map count")
    reduced = HALF_SIZE.get(spec["id"], ())
    for name, texture in textures.items():
        width, height = read(model.IMAGE)
        expected = (512, 512) if name in reduced else (texture["width"], texture["height"])
        check((width, height) == expected, "Wrong SHP1 map size")
        offset += 4 * width * height

    for level in ("near", "far"):
        audit = stats[level]
        (parts,) = read(model.COUNT)
        check(parts == audit["batches"], f"Wrong {level} batch count")
        vertices = indices = 0
        for _ in range(parts):
            count, elements, color, metal, light, blend, *_ = read(model.BATCH)
            check(max(color, metal, light) <= maps and blend <= 1, "Invalid SHP1 material")
            check(count >= 3 and elements >= 3 and elements % 3 == 0, "Invalid SHP1 mesh")
            vertices += count
            indices += elements
            offset += count * model.VERTEX.size + elements * model.COUNT.size
        check(
            vertices == audit["vertices"] and indices == 3 * audit["triangles"],
            f"Wrong {level} geometry counts",
        )
    check(offset == len(data), "Unexpected SHP1 payload size")


def pack(study):
    check(study in library.FLYABLE, f"Unknown flyable study: {study}")
    spec = library.specification(study)
    directory, stats = library.audited(spec, library.BUNDLED)
    packet = model.encode(spec, directory, stats, half_size_maps=HALF_SIZE.get(study, ()))
    verify(packet, spec, stats)
    return packet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write study.pack files in a new directory")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
    for study in library.FLYABLE:
        packet = pack(study)
        if args.output:
            with (args.output / f"{study}.pack").open("xb") as stream:
                stream.write(packet)
        print(f"{study}: {len(packet):,} bytes")


if __name__ == "__main__":
    main()

"""Independent RGB worlds. Each map may be omitted without losing its neighbors."""

from pathlib import Path
from struct import Struct
from zlib import crc32

ROOT = Path(__file__).resolve().parents[2] / "assets/studies/orbit/r01"
HEADER = Struct("<4s4I")
MAPS = {
    1: ("giant", 4096, 2048),
    2: ("ember", 512, 256),
    3: ("ash", 1024, 512),
    4: ("rust", 1024, 512),
    5: ("ochre", 1024, 512),
    6: ("ocean", 4096, 2048),
    7: ("luna", 2048, 1024),
    8: ("earth", 4096, 2048),
    9: ("night", 2048, 2048),
    10: ("violet", 2048, 2048),
    11: ("veil", 2048, 2048),
    12: ("cobalt", 2048, 2048),
    13: ("spire", 2048, 2048),
    14: ("coronet", 2048, 2048),
    15: ("furnace", 2048, 2048),
    16: ("shoal", 2048, 2048),
}


def pack(index, path):
    from PIL import Image

    name, w, h = MAPS[index]
    with Image.open(path, formats=["PNG"]) as im:
        if im.size != (w, h) or im.mode != "RGB" or im.is_animated:
            raise ValueError(f"Expected a static {w} by {h} RGB surface for {name}")
        pixels = im.tobytes()
    return HEADER.pack(b"SKY1", index, w, h, crc32(pixels)) + pixels


def available():
    for index, (name, _, _) in MAPS.items():
        try:
            yield index, pack(index, ROOT / (name + ".png"))
        except (OSError, ValueError) as exc:
            print(f"Skipping world study {name} ({exc})")

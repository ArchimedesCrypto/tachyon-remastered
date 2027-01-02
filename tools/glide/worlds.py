"""Independent RGB worlds. Each map may be omitted without losing its neighbors."""

from pathlib import Path

from . import rgb

ROOT = Path(__file__).resolve().parents[2] / "assets/studies/orbit/r01"
HEADER = rgb.HEADER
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
    17: ("cinder", 2048, 2048),
    18: ("industrial", 2048, 2048),
    19: ("hera", 2048, 2048),
    20: ("olympus", 2048, 2048),
    21: ("emerald", 4096, 2048),
    22: ("gas_giant", 4096, 2048),
    23: ("moon11", 4096, 2048),
    24: ("moon08", 4096, 2048),
    25: ("nereus", 2048, 2048),
    26: ("ophelia", 4096, 2048),
}


def pack(index, path):
    return rgb.encode(b"SKY1", index, MAPS[index], path)


def available():
    for index, (name, _, _) in MAPS.items():
        try:
            yield index, pack(index, ROOT / (name + ".png"))
        except (OSError, ValueError) as exc:
            print(f"Skipping world study {name} ({exc})")

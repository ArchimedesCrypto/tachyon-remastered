"""ICN1 UI plates in the checked-in retail key tables' one-based slot order."""

from pathlib import Path
import re

from . import tagged_plates
from .tagged_plates import HEADER, ENTRY

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "assets/studies"
FILENAME = "LabIcons.pack"


def slots():
    seen = {}
    for header, folder, count in (
        ("icon", "icons", 54), ("wire", "wireframes", 11),
        ("wingmen", "wingmen", 22), ("cargo", "cargo_icons", 35),
        ("equip_extra", "equip_extra", 50),
    ):
        if header == "equip_extra":
            yield Path("misc_2d/r01/cl1b.png"), tagged_plates.misc_keys()["CL1B"], (512, 512)
        source = (HERE / f"{header}_keys.h").read_text("ascii")
        rows = re.findall(r'\{"(\w+)", (?:Category::\w+, )?(?:(32|64), 32, )?0x([0-9a-f]{16})ULL\}', source)
        if len(rows) != count:
            raise ValueError(f"Unexpected {header} key table")
        for stem, width, tag in rows:
            if stem in ("CORONAM", "EMPMENU"):
                owner = "CORONA" if stem == "CORONAM" else "EMPBURST"
                if seen[owner] != (width, tag):
                    raise ValueError(f"{stem} no longer aliases {owner}")
                continue
            seen[stem] = width, tag
            name = stem.lower() if header == "wingmen" else stem
            size = (4 * int(width), 128) if width else (512, 512)
            yield Path(folder, "r01", name + ".png"), int(tag, 16), size


SLOTS = tuple(slots())
if len(SLOTS) != 171 or len({tag for _, tag, _ in SLOTS}) != len(SLOTS):
    raise ValueError("Unexpected icon key table")
MAX_BYTES = HEADER.size + sum(ENTRY.size + w*h*4 for _, _, (w, h) in SLOTS)


def pack(root=ROOT):
    return tagged_plates.pack(root, SLOTS, b"ICN1")

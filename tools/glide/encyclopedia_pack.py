"""ENC1 ship and location pairs in the driver's one-based retail key order."""

from pathlib import Path
import re

from . import tagged_plates
from .tagged_plates import HEADER, ENTRY

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "assets/studies"
FILENAME = "LabEncyclopedia.pack"
SIZE = (512, 512)
ROWS = re.findall(
    r'\{"([AB]_\w+)", "(encyclopedia(?:_locations)?/r01/[ab]_\w+\.png)", 0x([0-9a-f]{16})ULL\}',
    (HERE / "encyclopedia_keys.h").read_text("ascii"),
)
SLOTS = tuple((Path(path), int(tag, 16), SIZE) for _, path, tag in ROWS)
if len(SLOTS) != 64 or len({tag for _, tag, _ in SLOTS}) != 64:
    raise ValueError("Unexpected encyclopedia key table")
MAX_BYTES = HEADER.size + len(SLOTS) * (ENTRY.size + SIZE[0] * SIZE[1] * 4)


def pack(root=ROOT):
    return tagged_plates.pack(root, SLOTS, b"ENC1", modes=("RGB", "RGBA"))

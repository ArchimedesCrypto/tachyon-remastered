"""MED1 Job Board and TNS plates in the driver's one-based key order."""

from pathlib import Path
import re

from . import tagged_plates
from .tagged_plates import HEADER, ENTRY

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "assets/studies"
FILENAME = "LabMedia.pack"
BRIEFING = (768, 576)
NEWS = (512, 512)


def keys(name):
    return (HERE / f"{name}_keys.h").read_text("ascii")


FINA, FINA_CLEAR = (int(tag, 16) for tag in re.findall(
    r"\bTNS_FINA(?:_clear)? = 0x([0-9a-f]{16})ULL", keys("jake_strip")))


def slots():
    story = re.findall(r"0x([0-9a-f]{16})ULL, // (\w+)", keys("briefing_story"))
    if len(story) != 16:
        raise ValueError("Unexpected story key table")
    for tag, stem in story:
        yield Path("briefings_story", "r01", stem + ".png"), int(tag, 16), BRIEFING

    shared = None
    for header, folder, count, size in (
        ("briefing_bora", "briefings_bora", 15, BRIEFING),
        ("briefing_galspan", "briefings_galspan", 14, BRIEFING),
        ("tns_news", "tns_news", 16, NEWS),
    ):
        rows = re.findall(r'\{"(\w+)", 0x([0-9a-f]{16})ULL\}', keys(header))
        if len(rows) != count:
            raise ValueError(f"Unexpected {header} key table")
        for stem, tag in rows:
            if stem == "JOBBOR9T":
                shared = tag
            if stem == "JOBGAL9T":
                if tag != shared:
                    raise ValueError("JOBGAL9T no longer aliases JOBBOR9T")
                continue
            yield Path(folder, "r01", stem + ".png"), int(tag, 16), size
    yield Path("jake_strips/r01/tns_fina.png"), FINA, NEWS


SLOTS = tuple(slots())
if len(SLOTS) != 61 or len({tag for _, tag, _ in SLOTS} | {FINA_CLEAR}) != 62:
    raise ValueError("Unexpected media key table")
MAX_BYTES = HEADER.size + sum(ENTRY.size + w*h*4 for _, _, (w, h) in SLOTS)


def pack(root=ROOT):
    return tagged_plates.pack(root, SLOTS, b"MED1", modes=("RGB", "RGBA"),
                              resize_from={NEWS: (1024, 1024)})

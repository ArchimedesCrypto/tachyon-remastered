"""MED1 Job Board and TNS plates in the driver's one-based key order."""

from pathlib import Path
import re

from . import tagged_plates
from .tagged_plates import HEADER, ENTRY

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1] / "assets/studies"
FILENAME = "LabMedia.pack"
BRIEFING = (768, 576)
# Approximate the 256:161 aperture with dimensions divisible by four.
LARGE = (636, 400)
NEWS = (512, 512)
PREVIEW = (636, 448)
GATE = (504, 376)


def keys(name):
    return (HERE / f"{name}_keys.h").read_text("ascii")


FINA, FINA_CLEAR = (int(tag, 16) for tag in re.findall(
    r"\bTNS_FINA(?:_clear)? = 0x([0-9a-f]{16})ULL", keys("jake_strip")))


def family(header, count, size, *, lowercase=False):
    source = keys(header)
    rows = re.findall(r'\{"(\w+)", 0x([0-9a-f]{16})ULL\}', source)
    if not rows:
        rows = [(stem, tag) for tag, stem in re.findall(r"0x([0-9a-f]{16})ULL, // (\w+)", source)]
    if len(rows) != count:
        raise ValueError(f"Unexpected {header} key table")
    folder = header.replace("briefing_", "briefings_")
    for stem, tag in rows:
        if lowercase:
            stem = stem.lower()
        yield Path(folder, "r01", stem + ".png"), int(tag, 16), size


def slots():
    # Keep the original 61 slot numbers valid for existing sparse packs.
    yield from family("briefing_story", 16, BRIEFING)
    shared = None
    for card in family("briefing_bora", 15, BRIEFING):
        if card[0].stem == "JOBBOR9T":
            shared = card[1]
        yield card
    for card in family("briefing_galspan", 14, BRIEFING):
        if card[0].stem == "JOBGAL9T":
            if card[1] != shared:
                raise ValueError("JOBGAL9T no longer aliases JOBBOR9T")
            continue
        yield card
    yield from family("tns_news", 16, NEWS)
    yield Path("jake_strips/r01/tns_fina.png"), FINA, NEWS

    # Arena already stores JOBDI09T and JOBFR26T as one card.
    yield from family("briefing_arena", 16, BRIEFING)
    yield from family("briefing_large", 16, LARGE)
    yield from family("tns_news_charts", 15, NEWS)
    yield from family("tns_news_fleet", 20, NEWS)
    yield from family("tns_news_extra_a", 17, NEWS)
    yield from family("tns_news_extra_b", 17, NEWS)
    yield from family("tns_news_bulletins", 16, NEWS, lowercase=True)
    yield from family("tns_news_story", 16, NEWS, lowercase=True)

    # The alias uploads already belong to JOBDI09T, JOBGAL8T and JOBI06.
    for header, count, size in (
        ("briefing_small_a", 16, BRIEFING), ("briefing_small_b", 16, BRIEFING),
        ("briefing_large_a", 18, LARGE), ("briefing_large_b", 17, LARGE),
        ("briefing_large_c", 17, LARGE),
    ):
        for card in family(header, count, size, lowercase=True):
            if card[0].stem not in ("jobfr26t", "jobmys9t", "jpc_i06"):
                yield card
    for stem, tag in tagged_plates.misc_keys().items():
        if stem != "CL1B":
            size = PREVIEW if stem.startswith("MP_PRV") else GATE if stem == "MEGAGATE" else NEWS
            yield Path("misc_2d", "r01", stem.lower() + ".png"), tag, size


SLOTS = tuple(slots())
if len(SLOTS) != 290 or len({tag for _, tag, _ in SLOTS} | {FINA_CLEAR}) != 291:
    raise ValueError("Unexpected media key table")
MAX_BYTES = HEADER.size + sum(ENTRY.size + w*h*4 for _, _, (w, h) in SLOTS)


def pack(root=ROOT):
    # The driver maps the whole replacement to the visible quad. Exclude the
    # retail matte before filtering, including SOLG's 8x5 texel inset at 4x.
    crops = {path.stem: (0, 0, 1024, 644) for path, _, size in SLOTS if size == NEWS}
    crops["NWS_SOLG"] = (32, 20, 1024, 664)
    crops["megagate"] = (0, 0, *GATE)
    return tagged_plates.pack(root, SLOTS, b"MED1", modes=("RGB", "RGBA"),
                              resize_from={NEWS: (1024, 1024), LARGE: (1280, 805),
                                           GATE: (512, 512)}, crops=crops)

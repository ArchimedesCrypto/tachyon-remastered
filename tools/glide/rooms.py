"""A separate packet for each independently modeled room."""

from pathlib import Path

from . import rgb

ROOT = Path(__file__).resolve().parents[2] / "assets/studies/rooms/r01"
ROOMS = {
    1: ("alpha", 2880, 2160),
    2: ("chart", 2880, 2160),
    3: ("europa", 2880, 2160),
    4: ("galspan", 2880, 2160),
    5: ("bora", 2880, 2160),
    6: ("vegas", 2880, 2160),
    7: ("bora_dispatch", 2880, 2160),
    8: ("galspan_dispatch", 2880, 2160),
    9: ("quarantine", 2880, 2160),
}
WIDE_ROOMS = {slot: (ROOMS[slot][0], 3840, 2160) for slot in (1, 2, 3, 6, 7, 8, 9)}


def pack(index, *, wide=False):
    if wide:
        spec = WIDE_ROOMS[index]
        return rgb.encode(b"BAY2", index, spec, ROOT / "wide" / (spec[0] + ".png"))
    spec = ROOMS[index]
    return rgb.encode(b"BAY1", index, spec, ROOT / (spec[0] + ".png"))


def available(*, wide=False):
    registry = WIDE_ROOMS if wide else ROOMS
    for index, (name, _, _) in registry.items():
        try:
            yield index, pack(index, wide=wide)
        except (OSError, ValueError) as exc:
            print(f"Skipping room study {name} ({exc})")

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
}


def pack(index):
    spec = ROOMS[index]
    return rgb.encode(b"BAY1", index, spec, ROOT / (spec[0] + ".png"))


def available():
    for index, (name, _, _) in ROOMS.items():
        try:
            yield index, pack(index)
        except (OSError, ValueError) as exc:
            print(f"Skipping room study {name} ({exc})")

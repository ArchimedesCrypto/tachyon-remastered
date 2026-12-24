"""Optional original Blender stills for the Job Board. Slot IDs are persistent."""

from pathlib import Path

from . import rgb

ROOT = Path(__file__).resolve().parents[2] / "assets/studies/briefings/r01"
PICTURES = {
    1: ("hub", 768, 576),
    2: ("blockade", 768, 576),
    3: ("span", 768, 576),
    4: ("hospital", 768, 576),
    5: ("letzer", 768, 576),
    6: ("security", 768, 576),
    7: ("europa", 768, 576),
    8: ("combat", 768, 576),
    9: ("mines", 768, 576),
    10: ("convoy", 1280, 805),
    11: ("rescue", 1280, 805),
}


def pack(index):
    spec = PICTURES[index]
    return rgb.encode(b"ART1", index, spec, ROOT / (spec[0] + ".png"))


def available():
    for index, (name, _, _) in PICTURES.items():
        try:
            yield index, pack(index)
        except (OSError, ValueError) as exc:
            print(f"Skipping illustration {name} ({exc})")

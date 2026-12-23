"""Count differing pixels on either side of one registered image region."""

from math import ceil
from pathlib import Path
import re

from tools.glide.plates import STUDIES
from .session import CAPTURES, UHD, WIDTH, HEIGHT, require, session_name


def area(plate, size):
    require(size in ((WIDTH, HEIGHT), UHD), "Expected a lab display")
    require(not plate.moves, "This comparison needs a fixed region")
    x, y, w, h = plate.region
    scale = size[1] / HEIGHT
    offset = (size[0] - WIDTH * scale) / 2
    return (
        int(offset + x * scale),
        int(y * scale),
        ceil(offset + (x + w) * scale),
        ceil((y + h) * scale),
    )


def counts(before: Path, after: Path, plate):
    try:
        from PIL import Image
        import numpy as np
    except ImportError as exc:
        raise ValueError("For optional frame analysis install Pillow and NumPy") from exc
    with Image.open(before, formats=["PNG"]) as a, Image.open(after, formats=["PNG"]) as b:
        require(a.size == b.size and a.mode == b.mode == "RGB", "Choose two matching RGB lab captures")
        x0, y0, x1, y1 = area(plate, a.size)
        changed = np.any(np.asarray(a) != np.asarray(b), axis=2)
        inside = int(changed[y0:y1, x0:x1].sum())
        outside = int(changed.sum()) - inside
        return inside, outside


def compare(session, before, after, study):
    folder = CAPTURES / session_name(session)
    for name in (before, after):
        require(re.fullmatch("[a-z0-9][a-z0-9-]{0,47}", name), "Use a capture label")
    return counts(folder / (before + ".png"), folder / (after + ".png"), STUDIES[study][0])

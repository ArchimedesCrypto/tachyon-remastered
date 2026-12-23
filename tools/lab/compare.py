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


def consistency(paths):
    """Compare three control and three active frames, excluding motion within either set."""
    try:
        from PIL import Image
        import numpy as np
    except ImportError as exc:
        raise ValueError("For optional frame analysis install Pillow and NumPy") from exc
    require(len(paths) == 6, "Supply a six-frame set")

    def read(index):
        with Image.open(paths[index], formats=["PNG"]) as image:
            require(
                image.size in ((WIDTH, HEIGHT), UHD) and image.mode == "RGB",
                "Use an RGB capture from the lab",
            )
            return np.asarray(image)

    control, test = read(0), read(2)
    require(control.shape == test.shape, "Mismatched displays")
    static = np.ones(control.shape[:2], dtype=bool)
    for index, reference in ((1, control), (4, control), (3, test), (5, test)):
        frame = read(index)
        require(frame.shape == reference.shape, "Mismatched displays")
        static &= np.all(frame == reference, axis=2)
    require(static.any(), "No stable pixels in this set")
    # Use signed values. Avoid keeping six full-resolution images resident together.
    diff = np.max(np.abs(control.astype("int16") - test.astype("int16")), axis=2)
    diff[~static] = 0
    y, x = np.nonzero(diff)
    return dict(
        stable=int(static.sum()),
        moving=int((~static).sum()),
        changed=len(y),
        peak=int(diff.max()),
        beyond_two=int((diff > 2).sum()),
        bounds=[int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1] if len(x) else None,
    )


def compare_six(session, label):
    require(re.fullmatch("[a-z0-9][a-z0-9-]{0,45}", label), "Use a short capture label")
    folder = CAPTURES / session_name(session)
    return consistency([folder / f"{label}-{suffix}.png" for suffix in "abcdef"])

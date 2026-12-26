"""Station camera spans in the original 480-line coordinate system."""

from . import concourse

SPANS = {"4:3": 640, "16:9": 2560 / 3}


def dimensions(width, aspect):
    if aspect not in SPANS:
        raise ValueError("Expected 4:3 or 16:9")
    span = SPANS[aspect]
    width = width if width is not None else round(4.5 * span)
    return width, round(width * 480 / span)


def camera(aspect):
    """Lens in mm and vertical shift for a horizontal 36 mm sensor."""
    span = SPANS[aspect]
    return 36 * concourse.FOCAL / span, (concourse.HORIZON - 240) / span

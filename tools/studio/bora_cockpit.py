"""Bora windshield sections, coaming hardware and practical lighting."""

import argparse
from pathlib import Path
import sys

import bpy

from tools.studio import cabin, framing
from tools.studio.bulkhead import (
    Band,
    Deck,
    button,
    eye,
    hazard,
    keys,
    monitor,
    plating,
    rail,
    recess,
    screw,
    seam,
    selector,
    slider,
    strip,
    stud,
    tabs,
)
from tools.studio.cabin import area, cut, facing, loft, palette, slab, studio


def start():
    palette()
    plating()


def light(name):
    studio(name, (0.060, 0.056, 0.052), 0.75, -0.25)
    area(
        "Canopy light",
        (1, 0.92, 0.82),
        (0.1, 0.42, -0.10),
        (0, -0.06, -0.9),
        7,
        0.5,
        0.24,
    )
    area(
        "Dash light", (1, 0.92, 0.82), (0, 0.10, -0.42), (0, -0.28, -1.1), 1.5, 0.4, 0.1
    )
    for side in (-1, 1):
        tone = (1, 0.90, 0.78) if side < 0 else (0.90, 0.90, 1)
        area(
            "Pillar return",
            tone,
            (-0.34 * side, 0.02, -0.34),
            (0.2 * side, 0.08, -0.75),
            2.6,
            0.4,
        )
        area(
            "Knee light",
            tone,
            (-0.30 * side, -0.02, -0.40),
            (0.14 * side, -0.14, -1.0),
            1.7,
            0.3,
        )
    area("Outer sun", (1, 0.88, 0.76), (0.1, 0.9, -1.0), (0, -0.2, -1.0), 10, 0.5)


def shell(name, outline, depth=1.15, material="Seal"):
    """Return the edges along sight lines so deep castings keep their aperture."""
    rings = [[eye(x, y, d) for x, y in outline] for d in (depth, depth + 0.045)]
    loft(name, material, rings, 0.35)


def spar(a, b, c, d, *, dark=False, seams=(0.18, 0.42, 0.68, 0.87)):
    """Grooved frame with a secondary seal on the glass side."""
    face = Band([eye(*a), eye(*b)], [eye(*c), eye(*d)])
    colors = ("Seal", "Well") if dark else ("Hide", "Hide dark")
    rail(face, seams, first=colors[0], second=colors[1])
    if dark:
        face.plate("Blackened spine", "Channel", 0, 1, 0.56, 0.66, 1, 0.2, 0.9)
    face.bead("Rubber gasket", "Seal", 0.93, 0.85)
    face.bead("Worn edge", "Trim", 0.07, 0.45)
    return face


def header(x, y, w, h, depth, direction):
    """Paired louvres flanking a split chevron plate."""
    deck = facing(depth)
    slab("Header", "Hide", deck, cut(x - w / 2, y - h / 2, w, h, 2), 5, 0.8)
    for side in (-1, 1):
        u = x + min(0, side * w * 0.105)
        hazard(
            deck,
            u,
            y - h * 0.27,
            w * 0.105,
            h * 0.54,
            w * 0.055,
            h * 0.42,
            1,
            direction * side,
        )
        mid = x + side * w * 0.27
        recess(deck, cut(mid - w * 0.11, y - h * 0.21, w * 0.22, h * 0.42, 1))
        strip(deck, mid - w * 0.10, y - h * 0.14, w * 0.20, h * 0.28)
        for i in (-1, 1):
            screw(deck, x + side * w * 0.466, y + i * h * 0.28, 1.1)
        seam(
            deck,
            (x + side * w * 0.42, y - h * 0.45),
            (x + side * w * 0.42, y + h * 0.45),
        )


def plotter(x, y, w, h, depth):
    face = facing(depth)
    recess(face, cut(x - w / 2, y - h / 2, w, h, 3))
    monitor(face, x - w * 0.21, y - h * 0.25, w * 0.42, h * 0.5, 8, "sweep")
    for side in (-1, 1):
        tabs(face, x + side * w * 0.4 - 3, y - h * 0.31, 6, h * 0.62, 7, True)
        for end in (-1, 1):
            screw(face, x + side * w * 0.41, y + end * h * 0.41, 1.65)


def switchbank(a, b, c, *, lamps=False):
    """A raked side bench pinned at the inboard corner, outer end and foot."""
    deck = Deck(((0, 0), eye(*a)), ((180, 0), eye(*b)), ((0, 48), eye(*c)))
    slab("Bench", "Hide", deck, cut(-2, -2, 202, 58, 2), 6, 0.7)
    for x in (4, 65, 119):
        recess(deck, cut(x, 4, 50, 39, 2))
        for u in (x + 4, x + 46):
            for v in (8, 39):
                stud(deck, u, v, 1.3, 0.7)
    for x in (4, 119):
        if lamps and x == 4:
            button(deck, 15, 17, 4, "Pilot green")
            button(deck, 15, 30, 4, "Pilot red")
            hazard(deck, 26, 12, 19, 7, 8, 4, 1)
            keys(deck, 26, 24, 19, 11, 3, 2)
            continue
        keys(deck, x + 6, 12, 12, 22, 2, 3)
        slider(deck, x + 22, 17, 21, 0.74)
        slider(deck, x + 22, 28, 21, 0.25)
    keys(deck, 71, 10, 20, 26, 3, 3)
    selector(deck, 103, 25, 7)
    hazard(deck, 95, 9, 16, 6, 6, 4, 1)
    seam(deck, (1, 46), (180, 46))


def render(*args, builder):
    """Blender arguments after --: CABIN_DIR --wide [--samples 96] [--device OPTIX].

    Keep the original positional 4:3 renderer. Wide plates rebuild the extended
    geometry from the script and write only CABIN_DIR/wide/forward.png.
    """
    if "--wide" not in args:
        return cabin.render(*args, builder=builder)
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use background factory-startup Blender")
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--wide", action="store_true")
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--device", default="OPTIX")
    parser.add_argument("--width", type=int, choices=(960, 1920, 3840), default=3840)
    options = parser.parse_args(args)
    if not 1 <= options.samples <= 512:
        parser.error("Choose 1 to 512 samples")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builder(wide=True)
    scene = bpy.context.scene
    # Horizontal fit, unchanged eye and principal point. Pixel focal length
    # stays fixed as the sensor covers another 480 UHD pixels on each side.
    scene.camera.data.lens = 36 * cabin.FOCAL / framing.SPANS["16:9"]
    scene.render.resolution_x, scene.render.resolution_y = framing.dimensions(
        options.width, "16:9"
    )
    scene.cycles.samples = options.samples
    if options.device != "CPU":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = options.device
        prefs.get_devices()
        if not any(card.type == options.device for card in prefs.devices):
            raise RuntimeError("Missing selected render device")
        for card in prefs.devices:
            card.use = card.type == options.device
        scene.cycles.device = "GPU"
    folder = options.folder.resolve() / "wide"
    folder.mkdir(parents=True, exist_ok=False)
    scene.render.filepath = str(folder / "forward.png")
    scene.render.use_stamp_filename = False
    bpy.ops.render.render(write_still=True)
    strip_render_text(folder / "forward.png")


def strip_render_text(path):
    """Discard Blender stamps without re-encoding the RGBA or color profile."""
    png = path.read_bytes()
    offset = 8  # PNG signature
    chunks = [png[:offset]]
    while offset < len(png):
        size = int.from_bytes(png[offset : offset + 4], "big")
        end = offset + 12 + size  # length, type, data, CRC
        if png[offset + 4 : offset + 8] not in (b"tEXt", b"iTXt", b"zTXt"):
            chunks.append(png[offset:end])
        offset = end
    path.write_bytes(b"".join(chunks))

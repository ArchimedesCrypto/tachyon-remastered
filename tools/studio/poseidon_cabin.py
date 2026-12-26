"""Poseidon forward cabin. Render with Blender in factory-startup background mode.

A flat header with keystone plates drops into the top of the view and rises to
a wide canopy hoop on either side. One tall hooded instrument head stands alone
on the center line.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.galspan_render import frame_camera, render
from tools.studio.bulkhead import Band
from tools.studio.cabin import area, collection, cut, facing, slab, studio, tube
from tools.studio.galspan_cabin import (
    cowl,
    dress,
    key,
    keystone,
    lamps,
    reflect,
    scope,
    shell,
    smooth,
    studs,
    telltale,
    traced,
    whole,
)

# Metres from the pilot's eye to the middle of the ship.
MIDDLE = 0.0079
# Window edge and upper edge of the hoop, from the port sill to the header.
RIM = (
    (-355, 943, 0.48),
    (-308, 667, 0.48),
    (-251, 392, 0.48),
    (-210, 275, 0.48),
    (-163, 189, 0.48),
    (-117, 122, 0.48),
    (-67, 65, 0.48),
    (4, 17, 0.48),
    (35.5, 0, 0.48),
    (67, -17, 0.48),
    (137, 9, 0.53),
)
CROWN = (
    (-798, 1186, 0.33),
    (-723, 815, 0.33),
    (-631, 443, 0.33),
    (-567, 278, 0.33),
    (-476, 112, 0.33),
    (-404, 19, 0.33),
    (-321, -69, 0.33),
    (-245, -130, 0.33),
    (-170, -172, 0.33),
    (-95, -215, 0.33),
    (142, -94, 0.48),
)
FOLD = ((137, 9, 0.53), (233, 46, 0.63)), ((142, -94, 0.48), (226, -31, 0.59))
BEAM = ((233, 46, 0.63), (328.7, 46, 0.63)), ((226, -31, 0.59), (329, -31, 0.59))
FACE = (
    *((116, 605, 1.32), (243, 403, 1.32), (256, 386, 1.32), (265, 378, 1.32), (275, 372, 1.32)),
    *((285, 367, 1.32), (295, 364, 1.32), (304, 361, 1.32), (314, 360, 1.32), (324, 360, 1.32)),
)
COWL = (
    *((116, 594, 1.35), (243, 397, 1.35), (257, 380, 1.35), (267, 372, 1.35), (276, 366, 1.35)),
    *((286, 362, 1.35), (295, 358, 1.35), (305, 356, 1.35), (314, 355, 1.35), (324, 355, 1.35)),
)
SCALE = 0.8


def panel(band, a, b, tone, keyed=True):
    gap = 0.004 if band.last == 1 else 0.0014
    a, b = a + gap, b - gap
    band.plate("Window lip", "Teal dark", a, b, 0, 0.075, 3, 0.7, 0.4)
    band.plate("Lip bead", "Rubbed teal", a, b, 0.085, 0.10, 1.4, 0.3, 0.9)
    band.plate("Hoop plate", tone, a, b, 0.115, 0.90, 3, 0.7)
    band.plate("Upper bead", "Rubbed teal", a, b, 0.905, 0.925, 1.4, 0.3, 0.9)
    band.plate("Upper roll", "Teal dark", a, b, 0.93, 1.0, 3, 0.7, 0.4)
    if keyed:
        keystone(band, a, b, 0.19, 0.66, tone, 0.05)
    places = [(u, t) for u in (0.05, 0.95) for t in (0.16, 0.30, 0.45, 0.78)]
    studs(band, a, b, [*places, (0.35, 0.145), (0.65, 0.145), (0.3, 0.8), (0.7, 0.8)])


def hoop():
    collection("01  |  Canopy hoop")
    for side in (-1, 1):
        arc = smooth(4, traced(RIM), traced(CROWN))
        fold, beam = ([traced(p) for p in pair] for pair in (FOLD, BEAM))
        if side > 0:
            arc, fold, beam = ([reflect(p, MIDDLE) for p in pair] for pair in (arc, fold, beam))
        arc = Band(*arc)
        stops = [k / 10 for k in (0, 1.6, 3, 4.5, 6, 8.2, 10)]
        arc.plate("Hoop core", "Seal", 0, 1, 0, 1, 5, 0, -1.2)
        for i, (a, b) in enumerate(zip(stops, stops[1:])):
            panel(arc, a, b, "Teal dark" if i % 3 == 1 else "Teal steel")
        fold, beam = Band(*fold), Band(*beam)
        # The cores run on a little under the neighboring plates.
        for band in (fold, beam):
            band.plate("Header core", "Seal", -0.01, 1.01, 0, 1, 5, 0, -1.2)
        panel(fold, 0, 1, "Teal steel", keyed=False)
        panel(beam, 0, 1, "Teal steel")
        # A hinge bar closes each corner where the hoop turns into the header.
        for band, s in ((fold, 0), (beam, 0)):
            tube("Corner bar", "Teal dark", [band.flat(s, t) * 1.004 for t in (0.035, 1)], 2.2)


def head():
    collection("02  |  Instrument head")
    cowl(*(whole(traced(p, SCALE), MIDDLE * SCALE) for p in (COWL, FACE)))
    dash = facing(1.32 * SCALE)
    shell(dash, FACE)
    # The dark face leaves a grey shoulder beside the cowl.
    face = [(154, 560), (218, 452), (246, 413), (258, 399), (272, 381), (288, 370), (306, 365), (324, 363.5)]
    face = [*face, *[(648 - x, y) for x, y in reversed(face[:-1])]]
    slab("Face gap", "Seal", dash, [(324 + (x - 324) * 1.012, y - 0.9) for x, y in face], 1, 0, -0.2)
    slab("Head face", "Panel", dash, face, 3, 0.5, 0.9)
    slab("Face groove", "Well", dash, [(285, 371), (288.5, 370), (268, 500), (258, 500)], 1, 0, 1.2)
    slab("Groove lip", "Grey steel", dash, [(289.3, 370), (290.6, 370), (271, 500), (269, 500)], 1.4, 0.3, 1.9)
    ridge = [(361, 372), (363, 373), (377, 440), (390, 500), (386, 500), (373, 440)]
    slab("Face ridge", "Channel", dash, ridge, 1, 0.2, 1.4)
    # A deep collar seats the tall tube.
    collar = [(293, 385), (303, 374), (324, 369), (346, 374), (358, 386), (365, 416)]
    collar += [(358, 444), (340, 459), (324, 463), (306, 458), (290, 446), (284, 416)]
    slab("Tube collar", "Charcoal", dash, collar, 2, 0.6, 1.25)
    scope(dash, 325, 411.5, 33, 42)
    brace = [(273.5, 438), (277, 449), (300, 457), (323, 469), (345, 460), (366, 453)]
    lower = [(366, 456), (346, 465), (323, 476), (298, 464), (273, 454), (271.5, 443)]
    slab("Scope cradle", "Rubbed teal", dash, [*brace, *lower], 2.4, 0.5, 2.8)
    lamps(dash, [(247, 419), (268, 419), (257, 496), (205, 496)], 4.2, 11, 5)
    lamps(dash, [(384, 419), (399, 419), (412, 440), (440, 496), (394, 496)], 4.2, 12)
    telltale(dash, 270.5, 402.5, 5, 9.5)
    for x, y in ((279, 471), (369, 471), (302, 480), (346, 480)):
        key(dash, x, y, 5)
    for x, y in ((254, 411), (279, 377), (367, 380), (392, 411), (278, 424)):
        slab("Face screw", "Rubbed teal", dash, cut(x - 1.3, y - 1.3, 2.6, 2.6, 0.9), 1, 0.25, 1.8)


def shoulders():
    """Low outboard sills flank the open glass below the header."""
    collection("03  |  Shoulder plates")
    for side in (-1, 1):
        rim = traced([(-155, 351, 0.61), (-56, 429, 0.77), (-5, 498, 0.86)])
        base = traced([(-168, 451, 0.58), (-92, 521, 0.71), (-52, 580, 0.79)])
        if side > 0:
            rim, base = reflect(rim, MIDDLE), reflect(base, MIDDLE)
        sill = Band(*smooth(4, rim, base))
        sill.plate("Sill core", "Seal", 0, 1, 0, 1, 6, 0, -1.2)
        for a, b in ((0, 0.45), (0.45, 1)):
            panel(sill, a, b, "Teal dark")


def assemble(aspect="4:3"):
    dress()
    hoop()
    head()
    if aspect == "16:9":
        shoulders()
    studio("Poseidon", (0.050, 0.058, 0.066), 1.1, -0.2)
    frame_camera(aspect)
    area("Canopy light", (0.92, 0.97, 1), (0, 0.10, 0.12), (0, 0.22, -0.6), 4.2, 0.5, 0.2)
    for side in (-1, 1):
        tone = (1, 0.95, 0.88) if side < 0 else (0.84, 0.92, 1)
        area("Hoop return", tone, (-0.1 * side, 0.02, -0.12), (0.24 * side, 0.19, -0.5), 1.8, 0.2)
        area("Head light", tone, (0.34 * side, 0.12, -0.55), (0, -0.24, -1.05), 1.7, 0.2)
    area("Cowl light", (0.92, 0.97, 1), (0, 0.16, -1.0), (0, -0.2, -1.07), 3.4, 0.6, 0.2)


if __name__ == "__main__":
    render(assemble)

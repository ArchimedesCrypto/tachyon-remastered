"""Archangel forward cabin. Render with Blender in factory-startup background mode.

One tall canopy hoop frames the whole view, with a roof spar pointing forward
from the top. Two long switch consoles lead to the instrument head.
"""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.galspan_render import frame_camera, render
from tools.studio.bulkhead import Band
from tools.studio.cabin import Plane, area, collection, cut, facing, finish, quad, slab, studio
from tools.studio.galspan_cabin import (
    beam,
    crescent,
    dress,
    key,
    keystone,
    lamps,
    scope,
    selector,
    smooth,
    studs,
    telltale,
    traced,
)

# Window edge, fold and outer edge of the hoop. The pilot sits to starboard, and
# the crown leans the other way, so both halves are traced.
THROAT = (
    *((-12, 391, 1.15), (-8, 335, 1.12), (-2, 275, 1.10), (7, 215, 1.07), (21, 157, 1.05), (42, 101, 1.03)),
    *((71, 51, 1.01), (111, 8, 0.99), (164, -26, 0.98), (230, -48, 0.98), (311, -55, 0.97)),
    *((393, -47, 0.98), (461, -26, 0.98), (515, 8, 0.99), (557, 50, 1.01), (589, 101, 1.03), (611, 156, 1.05)),
    *((627, 214, 1.07), (638, 274, 1.10), (645, 333, 1.12), (651, 391, 1.15)),
)
FOLD = (
    *((-100, 431, 0.91), (-86, 358, 0.91), (-70, 283, 0.91), (-51, 211, 0.91), (-26, 144, 0.91), (4, 83, 0.91)),
    *((43, 29, 0.91), (91, -15, 0.91), (151, -49, 0.91), (223, -70, 0.91), (310, -77, 0.91)),
    *((399, -69, 0.91), (473, -48, 0.91), (534, -15, 0.91), (584, 29, 0.91), (625, 82, 0.91), (657, 143, 0.91)),
    *((683, 209, 0.91), (704, 281, 0.91), (723, 355, 0.91), (739, 431, 0.91)),
)
OUTER = (
    *((-119, 431, 0.91), (-104, 355, 0.91), (-88, 276, 0.91), (-67, 201, 0.91), (-42, 131, 0.91), (-10, 67, 0.91)),
    *((30, 11, 0.91), (81, -35, 0.91), (143, -70, 0.91), (219, -92, 0.91), (310, -100, 0.91)),
    *((403, -92, 0.91), (480, -70, 0.91), (544, -35, 0.91), (597, 11, 0.91), (639, 66, 0.91), (673, 130, 0.91)),
    *((700, 199, 0.91), (722, 274, 0.91), (741, 352, 0.91), (758, 431, 0.91)),
)
# The consoles sit closer than the original so their hardware keeps its weight.
SCALE = 0.6
# The two halves of the deck mirror across this line in the view.
AXIS = 318.8


def hoop():
    collection("01  |  Canopy hoop")
    throat, fold, outer = smooth(3, *(traced(p) for p in (THROAT, FOLD, OUTER)))
    face, flange = Band(throat, fold), Band(outer, fold)
    face.plate("Hoop core", "Seal", 0, 1, 0, 0.97, 5, 0, -1.4)
    flange.plate("Flange core", "Seal", 0, 1, 0.03, 1, 1, 0, -1.4)
    stops = [0, *[(10 + 1.75 * k) / 20 for k in range(-5, 6)], 1]
    for i, (a, b) in enumerate(zip(stops, stops[1:])):
        a, b = a + 0.0006, b - 0.0006
        tone = "Teal dark" if i % 3 == 1 else "Teal steel"
        face.plate("Window lip", "Teal dark", a, b, 0, 0.055, 3, 0.7, 0.4)
        face.plate("Lip bead", "Rubbed teal", a, b, 0.065, 0.085, 1.4, 0.35, 0.8)
        face.plate("Hoop plate", tone, a, b, 0.10, 0.90, 3, 0.7)
        face.plate("Fold bead", "Rubbed teal", a, b, 0.91, 0.935, 1.6, 0.35, 0.9)
        face.plate("Fold roll", "Flange", a, b, 0.945, 0.985, 1.6, 0.4, 0.2)
        keystone(face, a, b, 0.80, 0.33, tone, 0.055)
        studs(face, a, b, [(u, t) for u in (0.045, 0.955) for t in (0.15, 0.5, 0.86)], 0.9)
        studs(face, a, b, [(0.35, 0.86), (0.65, 0.86), (0.3, 0.17), (0.5, 0.17), (0.7, 0.17)], 0.8)
        # Short dark segments step around the outside of the hoop.
        for k in range(3):
            c, d = a + (b - a) * k / 3 + 0.0005, a + (b - a) * (k + 1) / 3 - 0.0005
            flange.plate("Outer flange", "Flange", c, d, 0, 0.60, 3, 0.8, 0.2 * (k % 2))
            flange.plate("Flange step", "Slate", c, d, 0.63, 0.99, 2, 0.3, -0.4)
            studs(flange, c, d, [(0.5, 0.3)], 0.8, 0.3)


def spar():
    collection("02  |  Roof spar")
    plane = Plane((676, -344, 0.68), (-45, -346, 0.67), (314, 48, 1.99))

    def row(y, inset=0.0):
        return (314 - 0.9188 * (48 - y) + inset, y), (314 + 0.9235 * (48 - y) - inset, y)

    slab("Spar core", "Seal", plane, [*row(-150), (314, 47.4)], 14, 0, -1.5)
    for top, bottom, tone in ((-150, -62, "Teal steel"), (-61, -14, "Teal dark"), (-13.4, 14.4, "Teal steel")):
        slab("Spar plate", tone, plane, [*row(top), *reversed(row(bottom))], 6, 0.8, 0)
    slab("Spar nose", "Teal dark", plane, [*row(15.2), (314, 48)], 6, 0.8, 0)
    slab("Nose cover", "Grey steel", plane, [*row(18.5, 6.5), (314, 40)], 2, 0.6, 1.6)
    slab("Spar band", "Rubbed teal", plane, [*row(9.6, 1.6), *reversed(row(12.2, 1.6))], 1.6, 0.4, 1.4)
    slab("Spar hatch", "Brushed teal", plane, [(292, -11), (336, -11), (330, 6), (298, 6)], 2, 0.6, 1.4)
    for x, y in ((284, -2), (344, -2), (296, 2.6), (332, 2.6), (301, 22.5), (327, 22.5), (314, 34)):
        slab("Spar bolt", "Rubbed teal", plane, cut(x - 0.9, y - 0.8, 1.8, 1.6, 0.6), 1, 0.25, 2.3)


def unit(panel, corners, kind, rng):
    """One switch module let into a console."""

    def part(name, tone, s0, t0, s1, t1, lift, thick=1.4, width=0.25):
        panel(name, tone, quad(corners, s0, t0, s1, t1), thick, width, lift)

    part("Module gap", "Seal", -0.012, -0.03, 1.012, 1.04, 0.5, 1, 0)
    part("Module lip", "Pale steel", 0, 0, 1, 1, 1.6, 2.4, 0.4)
    part("Module face", "Charcoal", 0.018, 0.05, 0.982, 0.92, 2.0, 1.2, 0.2)
    if kind == "bank":
        part("Service strip", "Console steel", 0.05, 0.10, 0.96, 0.2, 2.6)
        part("Readout well", "Well", 0.43, 0.26, 0.93, 0.62, 2.2, 0.6, 0)
        for s in (0.54, 0.65):
            part("Bank lamp", "Orange", s, 0.3, s + 0.085, 0.60, 3.0)
        part("Pilot well", "Well", 0.05, 0.28, 0.19, 0.62, 2.2, 0.6, 0)
        part("Pilot lamp", "Green low", 0.095, 0.36, 0.135, 0.55, 2.8)
        for i in range(4):
            s = 0.215 + i * 0.05
            part("Vent", "Seal", s, 0.27, s + 0.028, 0.58, 2.15, 0.4, 0)
            part("Vent fin", "Console steel", s + 0.03, 0.27, s + 0.042, 0.58, 2.8, 1, 0.1)
        part("Service cover", "Console steel", 0.70, 0.70, 0.95, 0.86, 2.8)
        for i in range(7):
            s = 0.06 + i * 0.088
            part("Switch cap", rng.choice(("Slate", "Console face", "Console steel")), s, 0.71, s + 0.07, 0.85, 2.8)
    elif kind == "strip":
        part("Lamp slot", "Well", 0.24, 0.16, 0.72, 0.60, 2.2, 0.6, 0)
        for s, tone in ((0.27, "Orange"), (0.42, "Red"), (0.52, "Orange"), (0.62, "Orange")):
            part("Slot lamp", tone, s, 0.24, s + 0.06, 0.54, 3.0)
        part("Slot rail", "Rubbed teal", 0.24, 0.66, 0.74, 0.71, 3.0, 1.2, 0.15)
        part("Strip cover", "Console steel", 0.77, 0.14, 0.96, 0.48, 2.8)
        for i in range(3):
            part("Switch cap", "Console face", 0.05 + i * 0.06, 0.2, 0.095 + i * 0.06, 0.56, 2.9)
        for i in range(9):
            s = 0.05 + i * 0.1
            part("Vent", "Seal", s, 0.78, s + 0.075, 0.86, 2.2, 0.4, 0)
        part("Strip key", "Slate", 0.79, 0.56, 0.86, 0.82, 2.9)
    elif kind == "relay":
        part("Relay well", "Well", 0.04, 0.12, 0.33, 0.82, 2.2, 0.6, 0)
        part("Relay lamp", "Orange", 0.09, 0.22, 0.29, 0.62, 3.0)
        part("Relay cover", "Console steel", 0.38, 0.12, 0.96, 0.52, 2.7)
        part("Relay lamp seat", "Seal", 0.74, 0.18, 0.94, 0.47, 2.9, 0.4, 0)
        part("Relay lamp", "Red", 0.78, 0.22, 0.91, 0.43, 3.4)
        part("Relay plate", "Console face", 0.38, 0.58, 0.96, 0.88, 2.6)
    else:
        part("Key plate", "Console steel", 0.05, 0.06, 0.96, 0.46, 2.6)
        for i in range(3):
            s = 0.42 + i * 0.17
            part("Switch cap", rng.choice(("Charcoal", "Console face")), s, 0.12, s + 0.13, 0.38, 3.2)
        part("Key well", "Well", 0.18, 0.52, 0.97, 0.88, 2.2, 0.6, 0)
        for i in range(5):
            s = 0.24 + i * 0.145
            part("Key lamp", "Yellow", s, 0.58, s + 0.075, 0.83, 3.0)


NEAR = (
    ("bank", ((14, 401.5), (116, 413.5), (124.5, 438.5), (23.5, 438))),
    ("strip", ((46.5, 439.5), (125, 440), (138, 461), (52.5, 467.5))),
    ("relay", ((119, 414), (148.5, 417.5), (158.5, 436.5), (127.5, 437))),
    ("keys", ((128, 438), (166.5, 437.5), (179, 458.5), (140, 461))),
)
FAR = (
    ("bank", ((165.5, 416.5), (228.5, 424.8), (235.5, 440.6), (173, 436.6))),
    ("strip", ((185, 437.8), (236, 441.6), (243, 457.8), (192, 455.8))),
    ("relay", ((230.5, 425.2), (252.5, 428.4), (258, 442), (237, 441))),
    ("keys", ((237.6, 442), (259, 443), (264.6, 458.2), (244.6, 457.8))),
)


def turned(points, side):
    return [p if side < 0 else (2 * AXIS - p[0], *p[1:]) for p in points]


def fitted(side, *pins):
    """Return a slab maker for one flat face of the port or starboard deck."""
    plane = Plane(*[(x, y, d * SCALE) for x, y, d in turned(pins, side)])

    def add(name, tone, outline, thick=2, width=0.4, lift=0.0):
        return slab(name, tone, plane, turned(outline, side), thick, width, lift)

    return add


def consoles(wide=False):
    for side in (-1, 1):
        collection("03  |  Port console" if side < 0 else "04  |  Starboard console")
        rng = Random(41 if side < 0 else 42)
        near = fitted(side, (-12, 391, 1.15), (146, 410, 1.72), (56, 483, 1.14))
        far = fitted(side, (146, 410, 1.72), (257, 425, 2.29), (193, 457, 1.72))
        end = fitted(side, (-12, 391, 1.15), (-100, 431, 0.91), (56, 483, 1.14))

        near("Console core", "Seal", [(-12, 391.5), (146, 410.5), (194, 458), (56, 484)], 14, 0, -1.6)
        near("Console face", "Console face", [(-11.4, 391), (146, 410), (193, 457), (56, 483)], 3, 0.7)
        far("Console core", "Seal", [(146, 410.5), (257.4, 425.4), (268.4, 460), (193, 458)], 10, 0, -1.6)
        far("Console face", "Console face", [(146.6, 410.1), (257, 425), (268, 459), (193.6, 457)], 3, 0.6)
        near("Top rail", "Console steel", [(-10, 392.2), (145, 410.8), (147, 412.8), (-8.6, 395)], 1.6, 0.4, 1.2)
        far("Top rail", "Console steel", [(147.6, 411.2), (256, 425.8), (256.6, 427.4), (149.4, 413)], 1.6, 0.4, 1.2)
        for add, units in ((near, NEAR), (far, FAR)):
            for kind, corners in units:
                unit(add, corners, kind, rng)
        for x, y in ((157, 416.4), (171, 434), (160, 424), (30, 446), (40, 462), (110, 408.6), (183, 451.4)):
            near("Console screw", "Rubbed teal", cut(x - 1, y - 0.9, 2, 1.8, 0.7), 1, 0.25, 1.0)
        # The end of the console drops away beside the pilot.
        # In the wide view the outer flange meets a return beyond the console fold.
        corner = [(-123, 428), (-130, 505)] if wide else [(-60, 505)]
        end("End core", "Seal", [(-12, 391.5), (-100, 431), *corner, (56, 505), (56, 483)], 6, 0, -1.4)
        end("End plate", "Console face", [(-12.6, 391.6), (-100, 431), *corner, (55.4, 505), (55.4, 483)], 3, 0.7)
        if wide:
            # Back the joint between the full-depth hoop and the nearer deck.
            end("Hoop gasket", "Seal", [(-122, 421), (-14, 382), (-9, 399), (-118, 448)], 4, 0, -9)
            end("Flange foot", "Teal dark", [(-122, 430), (-101, 431), (-65, 501), (-124, 501)], 3, 0.7, 1)
            end("Foot bead", "Rubbed teal", [(-102, 432), (-100, 432), (-66, 498), (-68, 498)], 2, 0.4, 1.6)
        end("End cover", "Console steel", [(-14, 408), (-52, 428), (-28, 480), (30, 477)], 2, 0.6, 1.4)
        for x, y in ((-10, 403), (3, 422), (16, 440), (30, 459), (41, 475)):
            end("Console screw", "Rubbed teal", cut(x - 1, y - 1, 2, 2, 0.7), 1, 0.25, 1.2)
        footwell(side)


def footwell(side):
    """Plated ledges run from the console feet to the instrument head."""
    ledge = fitted(side, (193, 457, 1.72), (164, 495, 1.71), (56, 483, 1.14))
    step = fitted(side, (193, 457, 1.72), (277, 459, 2.13), (164, 495, 1.71))
    ledge("Footwell core", "Seal", [(56, 484), (193, 458), (164, 497), (56, 500)], 6, 0, -1.6)
    step("Footwell core", "Seal", [(193, 458), (277, 460), (263, 484), (164, 497)], 6, 0, -1.6)
    for tone, outline in (
        ("Deck teal", [(56, 483), (100, 474.6), (62, 505), (10, 505)]),
        ("Deck teal", [(101, 474.4), (146, 466), (112, 505), (63, 505)]),
        ("Deck teal", [(147, 465.8), (193, 457), (164, 495), (113, 505)]),
    ):
        ledge("Footwell plate", tone, outline, 2.4, 0.5)
    ledge("Footwell strip", "Rubbed teal", [(60, 485), (190, 460), (189, 461.8), (59, 487.6)], 1.4, 0.3, 1.0)
    ledge("Footwell stroke", "Rubbed teal", [(168, 464.5), (173, 463.6), (150, 494), (143, 495)], 1.4, 0.3, 1.0)
    step("Footwell plate", "Deck teal", [(193.6, 457), (234, 458), (212, 490), (165, 494)], 2.4, 0.5)
    step("Footwell plate", "Deck teal", [(234.8, 458), (277, 459), (263, 484), (213, 490)], 2.4, 0.5)
    step("Footwell stroke", "Rubbed teal", [(239, 461.6), (243, 461.7), (226, 487), (221, 487)], 1.4, 0.3, 1.0)
    step("Footwell strip", "Rubbed teal", [(195, 460), (272, 461.8), (271.4, 463), (194, 461.4)], 1.4, 0.3, 1.0)


def head():
    collection("05  |  Instrument head")
    dash = facing(2.29 * SCALE)
    foot = Plane((257, 425, 2.29 * SCALE), (380, 425, 2.29 * SCALE), (268, 459, 2.13 * SCALE))
    arc = [(257, 425), (260, 407), (266, 384), (275, 364), (289, 350), (304, 344), (317, 343)]
    arc += [(330, 344), (345, 350), (360, 364), (370, 384), (376, 407), (380, 425)]
    slab("Head core", "Seal", dash, [(258, 420), (379, 420), (379, 428), (258, 428)], 8, 0, -1)
    slab("Head shell", "Teal steel", dash, arc, 12, 0.8, 0)
    slab("Head foot", "Teal steel", foot, [(257, 425), (380, 425), (368, 459.6), (268, 459.6)], 12, 0.6, 0)
    inner = [(262.4, 425.2), (264, 414), (270, 390), (276, 373), (283, 362), (291, 354.6), (304, 349.6)]
    inner += [(317.6, 348), (331, 349.6), (344, 354.6), (352, 362), (360, 373), (366, 389), (372.4, 414), (374, 425.2)]
    lower = [(262.4, 425), (374, 425), (363, 459), (273.5, 459)]
    for plane, outline in ((dash, inner), (foot, lower)):
        wide = [(318.3 + (x - 318.3) * 1.014, y - 0.5 if y < 420 else y) for x, y in outline]
        slab("Face gap", "Seal", plane, wide, 1, 0, 0.3)
        slab("Head face", "Console face", plane, outline, 2, 0.35, 1.0)
    # Bright caps and seams divide the teal surround.
    for a, b, c, d in ((283, 291, 288.4, 281.2), (345, 353, 354.8, 347.6)):
        slab("Surround cap", "Pale steel", dash, [(a, 355.8), (b, 355.8), (c, 357.6), (d, 357.6)], 1.2, 0.25, 1.3)
    for a, b, y in ((267.4, 272.4, 380.4), (364, 369, 380.4), (261, 266, 402), (370.4, 375, 402)):
        slab("Surround seam", "Seal", dash, [(a, y), (b, y), (b, y + 0.8), (a, y + 0.8)], 0.4, 0, 0.15)
    slab("Face groove", "Well", dash, [(291.6, 355), (295, 353.8), (294.6, 425), (290.6, 425)], 0.8, 0, 1.2)
    slab("Face groove", "Well", foot, [(290.6, 425), (294.6, 425), (293.6, 459), (290, 459)], 0.8, 0, 1.2)
    slab("Groove lip", "Console steel", dash, [(295.6, 354), (296.4, 354), (296, 425), (295.2, 425)], 1, 0.2, 1.7)
    slab("Tube collar", "Charcoal", dash, cut(296.6, 351.6, 44, 50, 20), 1.4, 0.5, 1.3)
    scope(dash, 318.4, 375, 20.4, 21, 7)
    crescent(dash, 318.2, 380.5, 26, 25.5, 3)
    lamps(dash, [(280.5, 382.5), (289, 382.5), (289, 424), (275, 424), (275, 393)], 2.3, 21, 4)
    lamps(dash, [(348, 382.5), (356, 382.5), (362.6, 394.5), (362.6, 424), (348, 424)], 2.3, 22)
    telltale(dash, 287, 374, 2.6, 5.6)
    for x, y in ((298.8, 406), (298.8, 412.6), (298.8, 419.2), (306.6, 411)):
        key(dash, x, y, 2.3)
        key(dash, 636.4 - x, y, 2.3)
    selector(foot, 321, 430.2, 6, 4.2)
    lamps(foot, [(273.4, 444), (288.8, 444), (288.8, 456.6), (277.8, 456.6)], 2, 23)
    lamps(foot, [(297, 444), (341, 444), (341, 456.6), (297, 456.6)], 2, 24)
    lamps(foot, [(347, 444), (364, 444), (359, 456.6), (347, 456.6)], 2, 25)
    # The plated step below the head.
    step = Plane((277, 459, 2.13 * SCALE), (360, 459, 2.13 * SCALE), (263, 480, 1.95 * SCALE))
    slab("Step core", "Seal", step, [(262, 459), (374, 459), (386, 490), (250, 490)], 5, 0, -1.4)
    slab("Step plate", "Brushed teal", step, [(269, 459.4), (367, 459.4), (377, 477), (259, 477)], 2.4, 0.5, 0)
    slab("Step edge", "Teal dark", step, [(258, 478), (378, 478), (384, 492), (252, 492)], 2.4, 0.4, 0)
    path = [(278, 474), (283, 474), (296, 463.6), (340, 463.6), (353, 474), (358, 474), (342.6, 461.8), (293.4, 461.8)]
    for corners in ((0, 1, 2, 7), (7, 2, 3, 6), (6, 3, 4, 5)):
        slab("Step stroke", "Rubbed teal", step, [path[k] for k in corners], 1.2, 0.2, 0.9)


def assemble(aspect="4:3"):
    dress()
    finish("Deck teal", (0.24, 0.30, 0.29), 0.3, 0.48, 0.85, 0.55)
    finish("Flange", (0.060, 0.060, 0.060), 0.45, 0.5, 0.8, 0.55)
    hoop()
    spar()
    consoles(aspect == "16:9")
    head()
    studio("Archangel", (0.050, 0.058, 0.066), 1.1, -0.2)
    frame_camera(aspect)
    # Narrow beams light the hoop and leave the consoles in shade.
    beam("Canopy light", (0.92, 0.97, 1), (0, 0.10, 0.10), (0, 0.55, -0.95), 4.0, 0.5, 95)
    for side in (-1, 1):
        tone = (1, 0.95, 0.88) if side < 0 else (0.84, 0.92, 1)
        beam("Hoop return", tone, (-0.12 * side, 0.02, -0.2), (0.45 * side, 0.25, -0.95), 5.5, 0.25, 75)
        area("Console light", tone, (0.05 * side, 0.12, -0.35), (0.24 * side, -0.27, -0.95), 0.55, 0.2)
    area("Spar return", (0.92, 0.97, 1), (0, 0.12, -1.5), (0, 0.56, -1.75), 2.2, 0.3)
    area("Head light", (0.95, 0.97, 1), (-0.2, 0.0, -0.75), (0, -0.25, -1.35), 0.5, 0.2)
    beam("Footwell light", (0.92, 0.97, 1), (0, 0.02, -1.0), (0, -0.4, -1.1), 3.2, 0.3, 105)


if __name__ == "__main__":
    render(assemble)

"""Pegasus forward cabin. Render with Blender in factory-startup background mode.

Two shoulder hoods wrap over the pilot and leave the canopy open between them.
A plated arch rings the nose glass, with a low instrument head inside it.
"""

from pathlib import Path
from random import Random
import sys

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.galspan_render import frame_camera, render
from tools.studio.bulkhead import Band
from tools.studio.cabin import area, collection, cut, facing, slab, studio
from tools.studio.galspan_cabin import (
    beam,
    cowl,
    dress,
    keystone,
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
MIDDLE = 0.0093
# Window edge of the port hood, then the matching edge behind the pilot in metres.
BROW = (
    *((-98, 396, 0.96), (-57, 279, 0.96), (-31, 225, 0.96), (-11, 184, 0.96), (13, 149, 0.96)),
    *((42, 117, 0.96), (75, 94, 0.96), (95, 82, 0.96), (118, 74, 0.96), (158, 65, 0.96)),
    *((180, 62, 0.96), (206, 60, 0.96), (231, 60, 0.96)),
)
BACK = (
    *((-0.88, -0.22), (-0.83, -0.08), (-0.78, 0.06), (-0.65, 0.29), (-0.62, 0.34)),
    *((-0.58, 0.38), (-0.53, 0.42), (-0.485, 0.445), (-0.44, 0.47), (-0.36, 0.50)),
    *((-0.32, 0.51), (-0.24, 0.525), (-0.16, 0.53)),
)
BEHIND = 0.19
# Outer lip, fold and window edge of the port half of the arch.
LIP = (
    *((73, 662, 1.29), (89, 582, 1.29), (109, 501, 1.29), (123, 465, 1.29), (143, 429, 1.29)),
    *((159, 408, 1.29), (177, 389, 1.29), (193, 376, 1.29), (214, 363, 1.29), (238, 352, 1.29)),
    *((263, 344, 1.29), (284, 340, 1.29), (298, 339, 1.29), (312, 338, 1.29), (325, 337, 1.29)),
)
FOLD = (
    *((73, 674, 1.26), (90, 591, 1.26), (110, 509, 1.26), (124, 472, 1.26), (144, 435, 1.26)),
    *((160, 414, 1.26), (179, 395, 1.26), (196, 381, 1.26), (217, 368, 1.26), (241, 356, 1.26)),
    *((264, 349, 1.26), (284, 345, 1.26), (299, 343, 1.26), (313, 342, 1.26), (325, 341, 1.26)),
)
THROAT = (
    *((124, 649, 1.39), (137, 568, 1.39), (154, 488, 1.39), (166, 454, 1.39), (180, 428, 1.39)),
    *((193, 409, 1.39), (208, 392, 1.39), (229, 378, 1.39), (247, 368, 1.39), (268, 359, 1.39)),
    *((288, 354, 1.39), (296, 352.4, 1.39), (303, 351, 1.39), (315, 349, 1.39), (324.6, 349, 1.39)),
)
FACE = (
    *((232, 622, 1.64), (241, 502, 1.64), (254, 476, 1.64), (264, 463, 1.64), (274, 453, 1.64)),
    *((284, 446, 1.64), (294, 441, 1.64), (304, 437, 1.64), (314, 436, 1.64), (324, 436, 1.64)),
)
COWL = (
    *((232, 609, 1.68), (241, 492, 1.68), (255, 466, 1.68), (265, 454, 1.68), (275, 444, 1.68)),
    *((284, 437, 1.68), (294, 432, 1.68), (304, 429, 1.68), (314, 427, 1.68), (324, 427, 1.68)),
)
# The arch and head sit closer than the original so their hardware keeps its weight.
ARCH, HEAD = 0.8, 0.65


def hoods(wide=False):
    for side in (-1, 1):
        collection("01  |  Port hood" if side < 0 else "02  |  Starboard hood")
        rng = Random(61 if side < 0 else 62)
        brow, back = traced(BROW), [Vector((x, y, BEHIND)) for x, y in BACK]
        end = [*traced([(231, 60, 0.96)]), Vector((-0.16, 0.53, BEHIND))]
        trim = [*traced([(239, 54, 0.97)]), Vector((-0.13, 0.54, BEHIND))]
        if side > 0:
            brow, back, end, trim = (reflect(p, MIDDLE) for p in (brow, back, end, trim))
        brow, back = smooth(3, brow, back)
        if wide:
            # Lengthen only the terminal section so plank seams stay registered.
            for edge in (brow, back):
                edge[0] = edge[0].lerp(edge[1], -4)
        hood = Band(brow, back)
        hood.plate("Hood core", "Seal", 0, 1, 0, 1, 6, 0, -1.4)
        # A dark roll meets the glass under one long rubbed bead.
        for i in range(6):
            a, b = i / 6 + 0.0007, (i + 1) / 6 - 0.0007
            hood.plate("Glazing roll", "Teal dark", a, b, -0.004, 0.020, 3, 0.7, 0.2)
            hood.plate("Glazing land", "Teal dark", a, b, 0.0225, 0.0505, 3, 0.5, -0.2)
        hood.bead("Hood bead", "Rubbed teal", 0.054, 1.3, 0, 1, 0.3)
        # Staggered planks run back over the pilot's head.
        for i in range(18):
            a, b = i / 18 + 0.0009, (i + 1) / 18 - 0.0009
            stops = [0.058, rng.uniform(0.12, 0.155), rng.uniform(0.21, 0.27), 0.42, 0.7, 1]
            for j, (c, d) in enumerate(zip(stops, stops[1:])):
                tone = rng.choice(("Teal steel", "Teal steel", "Brushed teal", "Teal dark"))
                rise = rng.uniform(-0.25, 0.25)
                hood.plate("Hood plank", tone, a, b, c + 0.0008, d - 0.0008, 3, 0.55, rise)
                if j < 3:
                    places = [(u, t) for u in (0.12, 0.88) for t in (c + 0.007, d - 0.007)]
                    studs(hood, a, b, places, 0.8, 0.2)
            if i % 3 == 1:
                span = b - a
                c, d = 0.075, stops[1] - 0.014
                hood.plate("Plank stiffener", "Rubbed teal", a + span * 0.42, b - span * 0.42, c, d, 1.4, 0.5, 1.4)
        edge = Band(end, trim)
        edge.plate("End core", "Seal", 0, 1, 0, 1, 2, 0, -1)
        edge.plate("End trim", "Pale steel", 0, 1, 0.02, 0.6, 2.4, 0.6)
        edge.plate("End seal", "Teal dark", 0, 1, 0.66, 1, 2.4, 0.5)
        studs(edge, 0, 1, [(s, 0.3) for s in (0.02, 0.05, 0.09, 0.14)], 0.6)


def arch():
    collection("03  |  Nose arch")
    lines = smooth(2, *(whole(traced(p, ARCH), MIDDLE * ARCH) for p in (LIP, FOLD, THROAT)))
    lip, face = Band(*lines[:2]), Band(*lines[1:])
    lip.plate("Lip core", "Seal", 0, 1, 0.02, 0.97, 0.4, 0, -0.5)
    lip.plate("Lip edge", "Teal steel", 0, 1, 0, 0.3, 0.7, 0.15)
    lip.plate("Lip", "Pale steel", 0, 1, 0.36, 1, 0.7, 0.2)
    # The arch is a thin wedge, so nothing thick may start at its fold.
    face.plate("Arch core", "Seal", 0, 1, 0.14, 0.98, 1.2, 0, -0.7)
    face.plate("Arch land", "Teal dark", 0, 1, 0.01, 0.16, 0.3, 0)
    stops = [0.5 + k * 0.0705 for k in range(-7, 8)]
    for i, (a, b) in enumerate(zip(stops, stops[1:])):
        a, b = a + 0.0012, b - 0.0012
        tone = "Teal steel" if i % 3 else "Teal dark"
        face.plate("Arch plate", tone, a, b, 0.17, 0.88, 1.6, 0.4)
        face.plate("Arch rim", "Teal dark", a, b, 0.90, 1, 1.8, 0.4, 0.2)
        keystone(face, a, b, 0.78, 0.30, tone, 0.07)
        studs(face, a, b, [(u, t) for u in (0.06, 0.94) for t in (0.21, 0.72)], 0.55)


def head():
    collection("04  |  Instrument head")
    cowl(*(whole(traced(p, HEAD), MIDDLE * HEAD) for p in (COWL, FACE)))
    dash = facing(1.64 * HEAD)
    shell(dash, FACE)
    face = [(249, 560), (258, 490), (268, 472), (279, 458), (290, 448.5), (306, 441), (324, 439)]
    face = [*face, *[(648 - x, y) for x, y in reversed(face[:-1])]]
    slab("Face gap", "Seal", dash, [(324 + (x - 324) * 1.014, y - 0.7) for x, y in face], 1, 0, -0.2)
    slab("Head face", "Console face", dash, face, 3, 0.5, 0.9)
    slab("Face groove", "Well", dash, [(285, 452), (288, 450), (288, 520), (284, 520)], 1, 0, 1.2)
    slab("Groove lip", "Console steel", dash, [(289, 449.6), (290.2, 449), (290.2, 520), (289, 520)], 1.4, 0.3, 1.9)
    slab("Face ridge", "Channel", dash, [(360, 450), (361.6, 451), (363, 520), (361.4, 520)], 1, 0.2, 1.4)
    scope(dash, 324, 476, 29, 32, 8)
    telltale(dash, 276, 475.5, 4, 8)
    for x, y in ((280.5, 462), (368, 462), (377, 473), (298, 449.4), (350, 449.4)):
        slab("Face screw", "Rubbed teal", dash, cut(x - 0.9, y - 0.9, 1.8, 1.8, 0.6), 1, 0.2, 1.8)


def assemble(aspect="4:3"):
    dress()
    hoods(aspect == "16:9")
    arch()
    head()
    studio("Pegasus", (0.050, 0.058, 0.066), 1.1, -0.2)
    frame_camera(aspect)
    beam("Canopy light", (0.92, 0.97, 1), (0, 0.08, 0.05), (0, 0.42, -0.8), 5, 0.4, 100)
    for side in (-1, 1):
        tone = (1, 0.95, 0.88) if side < 0 else (0.84, 0.92, 1)
        beam("Hood return", tone, (-0.12 * side, -0.05, -0.2), (0.42 * side, 0.25, -0.8), 5.5, 0.3, 80)
        beam("Arch light", tone, (0.1 * side, 0.12, -0.35), (0.24 * side, -0.18, -1.05), 4.5, 0.2, 42)
    area("Arch crown", (0.92, 0.97, 1), (0, 0.18, -0.95), (0, -0.2, -1.05), 1.5, 0.8, 0.25)
    area("Head light", (0.95, 0.97, 1), (-0.1, 0.02, -0.5), (0, -0.34, -1.07), 0.35, 0.2)


if __name__ == "__main__":
    render(assemble)

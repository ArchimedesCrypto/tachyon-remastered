"""Mace 44 forward cabin. Render with Blender in factory-startup background mode.

Two grooved pillars run from an overhead beam to a narrow console. Sloping
side benches carry the switchgear, and the engine shoulders fill the foot of
the side windows.
"""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.bora_cockpit import render
from tools.studio.bulkhead import (
    Band,
    Deck,
    button,
    eye,
    flip,
    guard,
    hazard,
    keys,
    monitor,
    plating,
    rail,
    recess,
    seam,
    selector,
    slider,
    strip,
    stud,
    tabs,
)
from tools.studio.cabin import area, collection, cut, facing, finish, palette, slab, studio, tube

# The cabin is symmetric about a line just to starboard of the sight.
AXIS = 321.5
SCALE = 0.5


def at(x, y, d):
    return eye(x, y, d, SCALE)


def sided(side, *points):
    points = [at(*p) for p in points]
    return points if side < 0 else flip(points, AXIS)


def band(side, first, second):
    return Band(sided(side, *first), sided(side, *second))


def pillars(side, wide):
    collection("02  |  Port frame" if side < 0 else "03  |  Starboard frame")
    rng = Random(44 + side)
    # A dark backing behind the ridge seals the joint between the two faces.
    ridge = band(side, ((41, -8, 1.06), (269, 363, 2.36)), ((54, -8, 1.06), (281, 361, 2.36)))
    ridge.plate("Ridge backing", "Channel", 0, 1, 0, 1, 2, 0)
    joint = band(side, ((269, 362, 2.36), (248, 420, 2.36)), ((285, 358, 2.36), (262, 420, 2.36)))
    joint.plate("Ridge backing", "Channel", 0, 1, 0, 1, 2, 0)
    head, knee, foot = (47, -8, 0.98), (275, 362, 2.24), (254, 419, 2.26)
    # The face toward the side window holds the glazing channel.
    main = band(side, (head, knee), ((44, 46, 1.02), (264, 367, 2.17)))
    rail(main, (0.17, 0.33, 0.52, 0.72))
    lower = band(side, (knee, foot), ((264, 367, 2.17), (246, 405, 2.15)))
    rail(lower, (0.52,), studs=False)
    # A plain face turns in toward the windshield and ends in a thin return.
    inner = band(side, ((47, -8, 0.99), (275, 362, 2.24)), ((84, 20, 1.03), (278, 355, 2.18)))
    inner.plate("Inner core", "Seal", 0, 1, 0, 1, 1, 0, -1.6)
    stops = [0, 0.13, 0.29, 0.46, 0.66, 0.84, 1]
    for a, b in zip(stops, stops[1:]):
        tone = rng.choice(("Hide", "Hide", "Hide dark"))
        inner.plate("Inner plate", tone, a + 0.0015, b - 0.0015, 0.02, 1, 2.4, 0.45)
        for s in (a + 0.02, b - 0.02):
            for t in (0.2, 0.8):
                stud(inner, s, t, 0.5, material="Trim")
    # The starboard glass is traced on its own, a little nearer the sight.
    shift, spread = (0, 0) if side < 0 else (3.4, -2.6)
    for a, b, tone in (
        (((84, 20, 1.03), (278, 355, 2.18)), ((89 + shift, 7, 1.05), (278 + shift, 345, 2.20)), "Hide dark"),
        (((44, 46, 1.02), (264, 367, 2.17)), ((38 + spread, 45, 1.03), (260, 365, 2.18)), "Hide dark"),
        (((264, 367, 2.17), (246, 405, 2.15)), ((260, 365, 2.18), (240, 401, 2.16)), "Hide dark"),
        (((246, 405, 2.15), (-76, 415, 1.04)), ((240, 401, 2.16), (-85, 407, 1.05)), "Hide"),
    ):
        band(side, a, b).plate("Window return", tone, 0, 1, 0, 1, 2, 0.3)
    # The outer pillar and the sill close the triangular side window.
    outer = band(side, (head, (-139, 454, 0.98)), ((44, 46, 1.02), (-76, 415, 1.04)))
    rail(outer, (0.24, 0.5, 0.75))
    sill = band(side, (foot, (-139, 454, 0.98)), ((246, 405, 2.15), (-76, 415, 1.04)))
    rail(sill, (0.17, 0.36, 0.56, 0.78))
    shell = band(side, (head, (-139, 454, 0.98)), ((-12, 12, 0.94), (-185, 420, 0.88)))
    if wide:
        # Back the expansion joints and close the hull outside the quarter plates.
        shell.plate("Quarter liner", "Seal", 0, 1, -0.25, 1, 2, 0, -3)
        wall = band(side, ((28, -15, 1.02), (-158, 430, 0.95)),
                    ((-150, -15, 0.91), (-250, 430, 0.81)))
        wall.plate("Outboard casing", "Hide dark", 0, 1, 0, 1, 4)
        rail(band(side, ((-3, -15, 0.93), (-182, 420, 0.87)),
                  ((-36, -15, 0.89), (-215, 420, 0.83))), (0.21, 0.47, 0.74))
    for i in range(4):
        shell.plate("Quarter plate", "Hide" if i % 2 else "Hide dark", i / 4 + 0.002, (i + 1) / 4 - 0.002, 0, 1, 3, 0.6)
        stud(shell, i / 4 + 0.03, 0.5, 0.7, material="Trim")
    # A cast clamp locks each corner of the canopy.
    corner = band(side, ((47, -8, 0.98), (10, 24, 0.95)), ((-60, -140, 0.6), (-110, -90, 0.55)))
    corner.plate("Corner plate", "Hide dark", 0, 1, 0, 1, 3, 0.6)
    grip = [corner.at(0.62, t, 2.6) for t in (0.04, 0.3)]
    tube("Canopy clamp", "Bright trim", grip, 5.4)
    backing = [(54, -16), (78, -16), (78, 8), (54, 8)]
    mitre = [(239.6, 402.7), (241.3, 401.2), (244, 399), (250, 402), (250, 410), (239.6, 410)]
    heel = [(271, 351), (277.7, 346.4), (283, 346.4), (283, 356), (271, 356)]
    for d, outline in ((0.56, backing), (1.2, mitre), (1.2, heel)):
        outline = outline if side < 0 else [(2 * AXIS - x, y) for x, y in reversed(outline)]
        slab("Joint backing", "Channel", facing(d), outline, 2, 0)
    for t in (0.07, 0.13, 0.19):
        corner.plate("Clamp strap", "Trim", 0.42, 0.84, t, t + 0.022, 5, 0.6, 7.4)


def overhead():
    collection("01  |  Overhead beam")
    # Drawing units place the edge of the beam at 10 and its top at 22.
    face = Deck(((64, 10), at(321, 19.5, 1.03)), ((6, 10), at(84, 19.5, 1.03)), ((64, 22), at(321, -26, 0.94)))
    slab("Beam core", "Seal", face, [(4, 10), (124, 10), (124, 24), (4, 24)], 8, 0, -0.8)
    for a, b in ((4, 18.6), (18.9, 47.8), (48.1, 79.9), (80.2, 109.1), (109.4, 124)):
        slab("Beam plate", "Hide", face, [(a, 10), (b, 10), (b, 24), (a, 24)], 3, 0.6)
    slab("Beam return", "Hide dark", face, [(5, 10), (123, 10), (123, 10.55), (5, 10.55)], 3, 0.5, 0.7)
    hazard(face, 51, 11.9, 26, 8.4, 5.2, 4.4, 0.9)
    slab("Hazard keel", "Hide", face, [(62.8, 11.6), (65.2, 11.6), (65.2, 20.6), (62.8, 20.6)], 1.6, 0.4, 1.7)
    for side in (-1, 1):

        def place(u):
            return u if side < 0 else 128 - u

        slab("Lamp slot", "Well", face, sorted_box(place(21), place(45), 12.4, 16.2), 0.8, 0, 0.35)
        for i in range(4):
            u = 22 + 5.9 * i
            slab("Slot bar", "Trim", face, sorted_box(place(u), place(u + 4.8), 12.9, 15.7), 1.6, 0.4, 1.4)
        bracket = [(6.4, 17), (10, 12.1), (17, 12.1), (17, 13), (10.6, 13), (7.6, 17)]
        slab("Beam bracket", "Trim", face, [(place(u), v) for u, v in bracket], 1.8, 0.35, 1.6)
        for u, v in ((19.8, 11.3), (46.8, 11.3), (49.2, 11.3), (33, 11.3)):
            stud(face, place(u), v, 0.7, 0.2, "Trim")


def sorted_box(a, b, top, bottom):
    a, b = min(a, b), max(a, b)
    return cut(a, top, b - a, bottom - top, 0.4)


def console():
    collection("04  |  Console")
    slab("Console shade", "Well", facing(1.2), [(258, 408), (385, 408), (389, 420), (397, 500), (241, 500), (252, 420)], 2, 0)
    upper = Deck(((0, 64), at(254, 419, 2.26)), ((128, 64), at(387, 419, 2.26)), ((20, 1), at(275, 362, 2.24)))
    lip = Band([at(275, 362, 2.24), at(368, 362, 2.24)], [at(278, 355, 2.18), at(365, 355, 2.18)])
    lip.plate("Windshield sill", "Hide", 0, 1, 0, 1, 3, 0.5)
    back = Band([at(278, 355, 2.18), at(365, 355, 2.18)], [at(278, 345, 2.20), at(365, 345, 2.20)])
    back.plate("Return core", "Seal", 0, 1, 0, 1, 1, 0, -1.6)
    back.plate("Windshield return", "Hide dark", 0, 0.498, 0, 1, 3, 0.4)
    back.plate("Windshield return", "Hide dark", 0.502, 1, 0, 1, 3, 0.4)
    slab("Oxide shroud", "Oxide", upper, [(20, 0.6), (107, 0.6), (127, 65), (0, 65)], 12, 1.4)
    slab("Console face", "Hide dark", upper, [(23, 7.6), (105, 7.6), (122, 63), (6, 63)], 2, 0.5, 0.8)
    face = Deck(*(((u, v), upper.at(u, v, 0.8)) for u, v in ((0, 0), (128, 0), (0, 64))))
    seam(face, (23.4, 8), (104.6, 8), (121.6, 62.4), (6.4, 62.4), (23.4, 8))
    for u in (44.6, 83.6):
        seam(face, (u, 8.4), (u, 62))
    recess(face, [(25.6, 10.6), (42.6, 10.6), (42.6, 60.2), (10.6, 60.2)], ((28.6, 14), (39.4, 14), (15.6, 57), (38.6, 57)))
    recess(face, cut(46.8, 10.6, 34.6, 49.6, 0.8), ((49.8, 14), (78.4, 14), (49.8, 57), (78.4, 57)))
    recess(face, [(85.8, 10.6), (102.6, 10.6), (117.4, 60.2), (85.8, 60.2)], ((89, 14), (100.4, 14), (89, 57), (112.6, 57)))
    keys(face, 25.4, 21, 15, 14, 3, 3)
    slab("Selector plate", "Well", face, cut(19.4, 39, 20.8, 14.6, 0.5), 0.6, 0, 0.75)
    selector(face, 29.8, 46.3, 5.6)
    monitor(face, 56, 24.4, 17.4, 22, 5, "sweep")
    tabs(face, 53, 13.2, 21.4, 2.6, 6)
    tabs(face, 53, 54.8, 21.4, 2.6, 6)
    keys(face, 88.8, 19.6, 11, 34, 2, 8)
    slab("Card slot", "Well", face, cut(104.4, 37, 3.4, 16, 0.4), 0.6, 0, 0.8)
    slab("Card edge", "Trim", face, cut(106.9, 37.4, 0.8, 15.2, 0.1), 1, 0.15, 1.4)

    lower = Deck(((0, 0), at(254, 419, 2.26)), ((128, 0), at(387, 419, 2.26)), ((19, 128), at(267, 466, 1.94)))
    slab("Lower console", "Hide dark", lower, [(0, 0), (128, 0), (109, 129), (19, 129)], 2.5, 0.8)
    seam(lower, (2.6, 2.2), (125.4, 2.2), (112.6, 90.6), (107, 126.4), (21, 126.4), (15.4, 90.6), (2.6, 2.2))
    seam(lower, (48, 2.4), (48, 90.4))
    for v in (48.4, 54.6):
        seam(lower, (48.2, v), (119, v))
    for v in (90.6, 94.6):
        seam(lower, (15.6, v), (112.4, v))
    recess(lower, [(7.6, 6), (45.4, 6), (45.4, 87.6), (19, 87.6)], ((12, 11), (41.4, 11), (24, 83.4), (41.4, 83.4)))
    recess(lower, [(50.6, 6), (121.6, 6), (116.2, 45.6), (50.6, 45.6)], ((54.4, 11), (117, 11), (54.4, 41.6), (112, 41.6)))
    recess(lower, [(50.6, 57.6), (114.6, 57.6), (110.6, 87.6), (50.6, 87.6)], ((54, 61.6), (109.4, 61.6), (54, 83.8), (106, 83.8)))
    recess(lower, [(20.8, 97.6), (107.4, 97.6), (103.6, 123.6), (24.4, 123.6)], ((25.6, 101.4), (102.6, 101.4), (28.6, 119.8), (99.6, 119.8)))
    monitor(lower, 18, 19.4, 23.4, 27, 2.2, "bearing")
    tabs(lower, 18.6, 51.2, 21.6, 4.4, 3)
    slab("Pilot lamp well", "Well", lower, cut(22, 61, 19, 17, 0.6), 0.6, 0, 0.8)
    for i, tone in enumerate(("Pilot green", "Pilot red", "Pilot red", "Pilot red")):
        slab("Pilot lamp", tone, lower, cut(24 + 8 * (i % 2), 63.6 + 6.4 * (i // 2), 6.6, 4.8, 0.5), 1.4, 0.3, 2.0)
    monitor(lower, 67.4, 14, 29, 22.6, 6, "sweep")
    keys(lower, 59.4, 65, 17.6, 18, 3, 3)
    guard(lower, 83, 67, 17, 12)
    keys(lower, 32, 104, 36, 12, 12, 2)
    strip(lower, 75.4, 102, 18, 5.4)
    strip(lower, 75.4, 110.6, 18, 5.4)

    collection("05  |  Foot well")
    floor = Deck(((0, 0), at(267, 466, 1.94)), ((128, 0), at(375, 466, 1.94)), ((0, 64), at(267, 522, 1.94)))
    slab("Foot well shade", "Well", floor, [(-60, -4), (188, -4), (188, 80), (-60, 80)], 3, 0, -16)
    for i in range(5):
        slab("Kick plank", "Planks", floor, cut(25.6 * i + 0.5, 0, 24.6, 64, 0.5), 4, 0.8, -4)


def bench(side):
    collection("06  |  Port bench" if side < 0 else "07  |  Starboard bench")
    far, near, heel = sided(side, (254, 419, 2.26), (-139, 454, 0.98), (-139, 583, 0.81))
    face = Deck(((275, 2), far), ((38, 0), near), ((20, 31), heel))
    slab("Bench core", "Hide dark", face, [(20, 0), (276, 0), (229, 33), (0, 33)], 14, 0)
    # Padded oxide trim runs under the window sill.
    slab("Oxide pad", "Oxide", face, [(20, -0.4), (277, 1.2), (270, 6.6), (18, 6.2)], 5, 1.4, 2.2)
    seam(face, (16, 8.6), (266, 8.6))
    seam(face, (0, 29.6), (232, 29.6))
    for start in (128, 0):

        def lay(u):
            return start + u

        # Panels end where the bench meets the slanting console.
        seam(face, (lay(8.6), 8.6), (lay(8.6), 29.4))
        seam(face, (lay(105.2), 8.6), (lay(105.2), 29.4))
        end = 98 if start else 103.4
        recess(face, [(lay(10.6), 10.4), (lay(103.4), 10.4), (lay(end), 28), (lay(10.6), 28)], ((lay(13.2), 13), (lay(13.2), 25.6), (lay(101), 13)))
        for u, w in ((18, 5), (24.4, 8.4), (34, 9.6), (46, 5), (52.2, 5.4)):
            for v in (13.4, 19):
                keys(face, lay(u), v, w, 4.4, 1, 1)
        guard(face, lay(60.4), 11.4, 9.4, 14, True)
        slider(face, lay(72.4), 16.2, 26, 0.88)
        slider(face, lay(72.4), 21.6, 26, 0.62)
        button(face, lay(113), 13.2, 1.9, "Pilot yellow")
        if not start:
            slab("Lamp block", "Well", face, cut(lay(116), 22, 10, 5, 0.4), 0.6, 0, 0.7)
            button(face, lay(118.6), 24.4, 1.5, "Pilot green")
            button(face, lay(123.4), 24.4, 1.5, "Pilot red")


def shoulders(side):
    """The engine housings outside the side windows."""
    collection("08  |  Engine shoulders")
    top = band(side, ((166, 419, 2.22), (-135, 447, 0.99)), ((114, 368, 2.22), (-90, 309, 1.05)))
    top.plate("Shoulder skin", "Smoked skin", 0, 1, 0, 1, 6, 0.8)
    for a, b, c, d in ((0.02, 0.2, 0.1, 0.95), (0.21, 0.44, 0.08, 0.95), (0.45, 0.7, 0.08, 0.95), (0.71, 0.96, 0.08, 0.95)):
        top.plate("Shoulder panel", "Smoked skin", a, b, c, d, 2, 0.6, 1.4)
        for s in (a + 0.02, b - 0.02):
            for t in (0.3, 0.6, 0.88):
                stud(top, s, t, 0.7, 1.4, "Trim")
    for s in (0.3, 0.56):
        top.plate("Worn stripe", "Ochre", s, s + 0.024, 0.12, 0.93, 2.4, 0.1, 3.0)
    points = [(166, 419, 2.22), (114, 368, 2.22), (138, 378, 2.52), (183, 457, 2.52)]
    cap = Band(sided(side, points[0], points[1]), sided(side, points[3], points[2]))
    cap.plate("Shoulder lip", "Ochre", 0, 1, 0, 1, 3, 0.5)


def assemble(*, wide=False):
    palette()
    plating()
    finish("Smoked skin", (0.075, 0.070, 0.066), 0.6, 0.48, 0.95, 0.6)
    overhead()
    for side in (-1, 1):
        shoulders(side)
        pillars(side, wide)
        bench(side)
    console()
    studio("Mace 44", (0.060, 0.056, 0.052), 0.75, -0.2)
    area("Canopy light", (1, 0.92, 0.82), (0.1, 0.42, -0.10), (0, -0.06, -0.9), 7, 0.5, 0.24)
    area("Dash light", (1, 0.92, 0.82), (0, 0.10, -0.42), (0, -0.28, -1.1), 1.5, 0.4, 0.1)
    for side in (-1, 1):
        # Each pillar takes a soft return from the far side of the canopy.
        tone = (1, 0.90, 0.78) if side < 0 else (0.90, 0.90, 1)
        area("Pillar return", tone, (-0.34 * side, 0.02, -0.34), (0.2 * side, 0.08, -0.75), 2.6, 0.4)
        area("Knee light", tone, (-0.30 * side, -0.02, -0.40), (0.14 * side, -0.14, -1.0), 1.7, 0.3)
    area("Outer sun", (1, 0.88, 0.76), (0.1, 0.9, -1.0), (0, -0.2, -1.0), 10, 0.5)


if __name__ == "__main__":
    render(*sys.argv[sys.argv.index("--") + 1 :], builder=assemble)

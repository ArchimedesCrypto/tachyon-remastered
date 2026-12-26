"""Europa orbital control deck. An original industrial set for a fixed camera.

The view looks down across a steel command podium to a hangar wall. The camera
is level, so the whole deck tips toward it by the pitch of that view. The live
displays stay square to the camera on their own layout coordinates.
"""

from math import cos, pi, sin
from random import Random

from .concourse import cabinet, lamps
from .sightline import (
    EYE,
    FOCAL,
    HORIZON,
    Plane,
    Set,
    add,
    blend,
    cross,
    curve,
    facing,
    patch,
    point,
    shrink,
    through,
    unit,
)

# The level lines of the deck meet this row, high in the frame.
PITCH = (HORIZON - 80) / FOCAL
UP = unit((0, -PITCH, 1))
FLOOR = Plane(add((0, 0, EYE), UP, -7.0), UP)


def standing(a, b):
    """A wall through two places on the tipped deck."""
    return Plane(a, cross(add(b, a, -1), UP))


WALL = standing(FLOOR.at(0, 218), FLOOR.at(640, 184))

# Permanent screens. Live UI and mouse coordinates are in the station's
# 640 by 480 layout, independent of display resolution.
CABINETS = {
    "News": (292, 51, 5.27, 49, 50),
    "Settings": (410, 58, 5.27, 41, 40),
    "Traffic": (357, 51, 5.27, 33, 36),
    "Map": (269, 245, 4.68, 83, 56),
    "Contracts": (398, 327, 3.019, 77, 66),
    "Pilot": (218, 384, 2.876, 84, 77),
    "Beacon": (385, 183, 24.6, 25, 36),
    "Status": (364, 222, 4.69, 27, 33),
    "Power": (444, 232, 4.9, 33, 44),
    "Guidance": (555, 190, 26.9, 23, 26),
}
# Hoods crop most displays to a canted opening. The live drawing in
# tools/glide/rooms.cpp uses the same corners, clockwise from the top left.
LENSES = {
    "News": ((279, 29), (306, 31), (308, 70), (280, 67)),
    "Settings": ((402, 41), (424, 43), (424, 75), (402, 73)),
    "Traffic": ((344, 34.5), (367, 36), (366, 68.5), (343, 66)),
    "Map": ((231, 223), (300, 218), (309, 258), (232, 271)),
    "Contracts": ((375, 304), (419, 295), (435, 343), (373, 358)),
    "Pilot": ((190, 347), (250, 349), (246, 422), (180, 418)),
    "Beacon": ((377, 168), (393, 167), (394, 197), (378, 199)),
    "Guidance": ((548, 179), (562, 178), (562, 200), (548, 201)),
}
# Small stencils over the two native doors.
SIGNS = (
    ("EXIT", 86, 169.4, WALL.at(86, 169.4, 2.75)[1], 0.17),
    ("HANGAR   03", 226, 122.4, WALL.at(226, 122.4, 0.62)[1], 0.19),
)


def rect(name, grow=0.0):
    u, v, _, w, h = CABINETS[name]
    w, h = w / 2 + grow, h / 2 + grow
    return [(u - w, v - h), (u + w, v - h), (u + w, v + h), (u - w, v + h)]


def glass(k, name, rim, deep=0.2, shell="Brushed dark", lip=0.045):
    cabinet(k, facing(CABINETS[name][2]), rect(name), rim, deep, shell, "Gunmetal", lip)


def hood(k, name, outer, shell="Brushed", lip=0.06, deep=0.1):
    """Mask a square display with a heavy canted bezel."""
    plane = facing(CABINETS[name][2])
    lens = LENSES[name]
    ledge = [blend(a, b, 0.3) for a, b in zip(lens, outer)]
    k.slab("Screen", plane, rect(name), 0.02)
    k.slab(shell, plane, outer, deep, 0.012, -0.024)
    k.frame(shell, plane, outer, ledge, lip + 0.02, 0.014, lip)
    k.frame("Charred", plane, ledge, lens, lip * 0.6, 0.005, lip * 0.62)
    k.frame(
        "Gunmetal", plane, [blend(a, b, 0.09) for a, b in zip(lens, ledge)], lens, 0.01, 0, lip * 0.62 + 0.004
    )


def deck(k):
    rng = Random(61)
    k.group = "Hangar deck"
    along = unit((0, 1, PITCH))
    base = FLOOR.at(320, 300)
    c, s = cos(0.42), sin(0.42)
    ahead = add(tuple(v * c for v in along), (-s, 0, 0))
    side = add(tuple(v * s for v in along), (c, 0, 0))

    def spot(i, j, lift=0.0):
        return add(add(add(base, side, i), ahead, j), UP, lift)

    size = 2.35
    for i in range(-9, 10):
        for j in range(-7, 9):
            corners = [
                spot((i + a) * size, (j + b) * size)
                for a, b in ((0.006, 0.006), (0.994, 0.006), (0.994, 0.994), (0.006, 0.994))
            ]
            tone = rng.choice(("Deck slate", "Deck slate", "Deck slate dark"))
            k.loft(tone, [[add(p, UP, h) for p in corners] for h in (0.0, -0.07)], 0.012)
    k.slab("Soot", FLOOR, [(-900, 640), (1500, 640), (900, 140), (-300, 140)], 0.1, 0, -0.09)


def curb(k, outline, pitch=17.0, slant=(1.0, 0.5), lift=0.2):
    """A painted rim around an open service pit."""
    k.slab("Charred", FLOOR, outline, 0.2, 0.02, lift)
    k.stripes("Hazard yellow", FLOOR, shrink(outline, 0.3), pitch, 0.5, slant, lift + 0.004)


def beacon(k, a, b, lift=0.16):
    """A short white strip light under the edge of a pit."""
    drop = (0, 3.2)
    k.slab(
        "Charred",
        FLOOR,
        [add(a, (-3, -1.6)), add(b, (3, -1.6)), add(b, (3, 4)), add(a, (-3, 4))],
        0.1,
        0.02,
        lift,
    )
    k.slab("Tube", FLOOR, [a, b, add(b, drop, 0.5), add(a, drop, 0.5)], 0.03, 0.006, lift + 0.03)


def pits(k):
    k.group = "Service pits"
    for hole in (
        [(-8, 262), (78, 261), (95, 312), (-8, 346)],
        [(129, 254), (206, 238), (212, 280), (171, 304)],
        [(462, 208), (520, 200), (566, 196), (650, 206), (650, 236), (520, 246), (462, 238)],
    ):
        k.slab("Soot", FLOOR, hole, 0.02, 0, 0.012)
    # Canted wall plates catch the strip lights below deck level.
    for plate in (
        [(26, 278), (43, 274), (41, 319), (9, 326)],
        [(46, 274), (73, 267), (82, 303), (57, 332)],
        [(9, 328), (42, 321), (50, 331), (20, 339)],
        [(-8, 282), (22, 279), (6, 324), (-8, 330)],
        [(140, 266), (190, 256), (200, 276), (168, 298)],
        [(196, 250), (206, 246), (209, 276), (203, 276)],
        [(474, 220), (524, 208), (538, 222), (538, 238), (474, 234)],
        [(540, 206), (574, 204), (566, 222), (546, 234)],
        [(578, 206), (640, 212), (640, 230), (572, 222)],
    ):
        k.slab("Pit plate", FLOOR, plate, 0.04, 0.01, 0.06)
    curb(k, [(-8, 255), (79, 253.4), (83, 259), (-8, 261.4)], 24)
    curb(k, [(77, 260), (92, 258), (112, 304), (95, 312)], 27, (0.36, 1))
    curb(k, [(-8, 344), (95, 312), (112, 304.6), (112, 311), (-8, 356)], 40)
    curb(k, [(114, 252.6), (172, 241), (174, 245), (127, 254)], 22)
    curb(k, [(114, 253.4), (129, 252), (171, 302), (152, 307)], 27, (0.5, 1))
    curb(k, [(462, 239), (520, 248), (520, 252.6), (462, 243)], 22)
    for a, b in (
        ((-2, 268), (4, 268)),
        ((46, 263.6), (67, 265.4)),
        ((135, 256), (145, 251)),
        ((179, 246.6), (192, 243)),
        ((470, 206.4), (486, 204.4)),
        ((493, 203.6), (507, 201.8)),
        ((513, 200.8), (527, 199)),
        ((533, 198), (546, 196.4)),
        ((558, 195.6), (576, 195.6)),
        ((585, 197), (604, 199.4)),
        ((615, 201.4), (636, 204.6)),
        ((386, 220), (397, 220)),
        ((407, 222), (424, 227)),
    ):
        beacon(k, a, b)


def panels(k):
    """Rolled wall cladding, narrow ports and exposed service lines."""
    rng = Random(9)
    k.group = "Hangar wall"
    for bay in (
        [(-8, 93), (128, 93), (128, 224), (-8, 232)],
        [(128, 93), (316, 93), (316, 127), (128, 127)],
        [(262, 127), (380, 127), (380, 212), (262, 212)],
        [(316, 93), (650, 93), (650, 123), (316, 123)],
        [(494, 123), (650, 123), (650, 200), (494, 200)],
    ):
        k.slab("Enamel", WALL, bay, 0.3)
    k.slab("Enamel", WALL, [(-8, -8), (650, -8), (650, 78), (-8, 74)], 0.3)
    top, low = [(-8, 74), (320, 76), (650, 78)], [(-8, 93), (320, 93), (650, 93)]
    k.skin(
        "Enamel",
        [WALL.at(*p, 0.02) for p in top],
        [WALL.at(*p, 0.55) for p in low],
        add((0, 0, 0), WALL.normal, -0.2),
        0.02,
    )
    k.skin(
        "Enamel dark",
        [WALL.at(*p, 0.55) for p in low],
        [WALL.at(p[0], p[1] + 1.6, 0.1) for p in low],
        add((0, 0, 0), WALL.normal, -0.2),
    )
    for u in range(-6, 640, 31):
        for v0, v1 in ((94.5, 108), (109, 122)):
            if rng.random() < 0.3 or (145 < u + 14 < 305 and v0 > 100):
                continue
            w = rng.choice((11, 16, 22, 27))
            shift = rng.uniform(0, 5)
            quad = [
                (u + shift, v0),
                (u + shift + w, v0),
                (u + shift + w, v1 - rng.choice((0, 0, 4))),
                (u + shift, v1),
            ]
            k.slab("Soot", WALL, quad, 0.01, 0, 0.006)
            k.slab("Enamel", WALL, shrink(quad, 0.34), 0.05, 0.01, 0.045)
    for quad in (
        [(16, 152), (30, 152), (24, 212), (7, 214)],
        [(112, 128), (126, 130), (122, 148), (114, 154)],
        [(118, 158), (132, 158), (147, 210), (134, 214)],
        [(124, 100), (145, 100), (145, 118), (124, 118)],
        [(496, 128), (504, 128), (501, 176), (494, 178)],
    ):
        k.slab("Soot", WALL, quad, 0.01, 0, 0.006)
        k.slab("Enamel", WALL, shrink(quad, 0.5), 0.06, 0.012, 0.05)
    k.group = "Upper ports"
    for hole in (
        [(-8, -4), (5, 2), (10, 53), (6, 62), (-8, 66)],
        [(129, 16), (203, 20), (203, 74), (138, 71), (127, 62)],
        [(424, 40), (529, 50), (509, 71), (500, 83), (424, 80)],
        [(560, 58), (650, 62), (650, 89), (550, 85)],
    ):
        u, v = (sum(p[i] for p in hole) / len(hole) for i in (0, 1))
        rim = [(u + (a - u) * 1.05, v + (b - v) * 1.09) for a, b in hole]
        k.frame("Enamel dark", WALL, rim, hole, 0.3, 0.02, 0.12)
        k.slab("Void", WALL, hole, 0.02, 0, 0.03)
        for _ in range(9):
            a = blend(hole[0], hole[2], rng.uniform(0.1, 0.9))
            b = blend(hole[1], hole[3], rng.uniform(0.1, 0.9))
            su, sv = blend(a, b, rng.uniform(0.1, 0.9))
            r = rng.choice((0.14, 0.18, 0.24))
            tone = rng.choice(("Star", "Star dim", "Star dim"))
            k.slab(tone, WALL, [(su - r, sv), (su, sv - r), (su + r, sv), (su, sv + r)], 0.01, 0, 0.05)
    k.slab("Gunmetal", WALL, [(82, -8), (205, -8), (205, 17), (92, 8)], 0.4, 0.03, 0.5)
    k.slab("Brass", WALL, [(100, 1), (200, 9), (200, 11), (100, 3)], 0.06, 0.01, 0.55)
    k.group = "Service lines"
    for path in (
        [(-8, 92.6), (12, 92.6), (22, 94.6), (27, 101), (30, 118), (35, 150)],
        [
            (112, -8),
            (111, 20),
            (110, 38),
            (108, 41),
            (100, 41.4),
            (98, 45),
            (97.6, 70),
            (98, 100),
            (101, 120),
            (103, 136),
        ],
        [
            (371, 96),
            (374, 98),
            (420, 98.8),
            (470, 99.8),
            (497, 100),
            (499.6, 103),
            (500, 116),
            (498, 136),
            (496, 156),
        ],
    ):
        k.tube("Gold line", [WALL.at(u, v, 0.66) for u, v in curve(path, 4)], 0.075, 10)
    for u in (328, 333.6):
        k.tube("Gold line", [WALL.at(u, 96, 0.6), WALL.at(u, 138, 0.6)], 0.06, 10)


def hangar(k):
    k.group = "Blast door"
    outer = [(126, 149), (143, 127), (263, 126), (283, 139), (272, 192), (154, 217)]
    inner = [(138, 149), (149, 134), (251, 133), (260.6, 143), (251.6, 193), (154, 201)]
    k.frame("Enamel green", WALL, outer, inner, 1.0, 0.05, 0.5)
    k.frame("Enamel green", WALL, [blend(a, b, 0.72) for a, b in zip(outer, inner)], inner, 0.3, 0.03, 0.62)
    leaf = [(134, 149), (146, 131), (254, 130), (265, 143), (256, 198), (150, 206)]
    k.slab("Door olive", WALL, leaf, 0.2, 0, -0.35)
    for v in (143, 158, 172, 186):
        k.slab("Soot", WALL, [(140, v), (260, v - 1.5), (260, v - 0.8), (140, v + 0.7)], 0.02, 0, -0.345)
    chevron = [(160, 150.4), (240.4, 147.4), (205, 179.6)]
    k.slab("Cast grey", WALL, chevron, 0.01, 0, -0.343)
    k.stripes("Hazard faded", WALL, chevron, 19.0, 0.52, (1, 0.75), -0.34)
    for u in (149, 252):
        for v in (154, 166, 178):
            k.ball("Gunmetal", WALL.at(u + (v - 150) * (0.13 if u < 200 else -0.1), v, -0.3), 0.07, 8)
    # Curved jambs step back beside the opening.
    for quad, lift in (
        ([(277, 127), (290, 126.6), (303, 139), (291, 190), (274, 192), (285, 140)], 0.34),
        ([(292.6, 126.6), (303, 127), (315.6, 140), (305, 188), (293, 189.6), (305, 139.4)], 0.2),
    ):
        k.slab("Enamel green", WALL, quad, 0.7, 0.07, lift)
    k.slab("Enamel dark", WALL, [(264, 146), (277, 146), (271, 186), (260, 188)], 0.05, 0.02, 0.54)
    for v in (150, 160, 170, 179):
        k.slab("Charred", WALL, [(267, v), (274, v), (273, v + 4), (266, v + 4)], 0.05, 0.012, 0.58)
    k.slab("Enamel dark", WALL, [(149, 120), (170, 107), (281, 107), (298, 119)], 0.2, 0.02, 0.3)
    k.slab("Charred", WALL, [(158, 117.6), (173, 109), (190, 109), (196, 117)], 0.08, 0.01, 0.34)
    k.slab("Charred", WALL, [(262, 117), (258, 109), (279, 109), (291, 117.6)], 0.08, 0.01, 0.34)
    k.slab("Tube", WALL, [(203, 110.6), (252, 110.6), (255, 114.8), (199, 114.8)], 0.05, 0.02, 0.4)
    k.slab("Enamel dark", WALL, [(199, 118.4), (253, 118.4), (253, 126), (199, 126)], 0.08, 0.02, 0.56)
    k.group = "Port hatch"
    k.slab("Soot", WALL, [(-8, 137), (5, 140), (14, 149), (5, 198), (-8, 200)], 0.05, 0, 0.02)
    k.tube(
        "Enamel dark", [WALL.at(u, v, 0.2) for u, v in ((-8, 136), (5, 139), (14.6, 149), (4, 216))], 0.13, 10
    )


def post(k, rows, slats, rungs, trim=(0.0, 1.0)):
    """A rounded cast buttress with a caged ladder up its spine."""
    left = [WALL.at(r[1], r[0], 0) for r in rows]
    a = [WALL.at(r[2], r[0], r[5]) for r in rows]
    b = [WALL.at(r[3], r[0], r[5]) for r in rows]
    right = [WALL.at(r[4], r[0], 0) for r in rows]
    # Soft shoulders hold the taper between the wall and the ladder face.
    p = [add(blend(x, y, 0.55), WALL.normal, 0.28 * r[5]) for x, y, r in zip(left, a, rows)]
    q = [add(blend(x, y, 0.55), WALL.normal, 0.28 * r[5]) for x, y, r in zip(right, b, rows)]
    k.loft("Cast grey", list(map(list, zip(left, p, a, b, q, right))), 0.03)

    def face(v, s, lift=0.0):
        for i in range(len(rows) - 1):
            if rows[i][0] <= v <= rows[i + 1][0]:
                t = (v - rows[i][0]) / (rows[i + 1][0] - rows[i][0])
                return add(blend(blend(a[i], a[i + 1], t), blend(b[i], b[i + 1], t), s), WALL.normal, lift)
        raise ValueError("Outside the buttress")

    v0, v1 = slats
    stops = [v0, *(r[0] for r in rows if v0 < r[0] < v1), v1]
    k.skin(
        "Enamel dark",
        [face(v, 0.08, 0.03) for v in stops],
        [face(v, 0.92, 0.03) for v in stops],
        add((0, 0, 0), WALL.normal, -0.1),
    )
    for s in trim:
        k.tube("Foil", [face(v, 0.02 + 0.96 * s, 0.04) for v in stops], 0.095, 10)
    for v in rungs:
        tone = "Soot" if v < 125 else "Raw steel"
        rung = [
            face(v, 0.24, 0.06),
            face(v, 0.76, 0.06),
            face(v + 2.1, 0.76, 0.06),
            face(v + 2.1, 0.24, 0.06),
        ]
        k.loft(tone, [rung, [add(c, WALL.normal, -0.05) for c in rung]], 0.008)
    return face


def buttresses(k):
    k.group = "Port buttress"
    # Layout row, outer and inner edges, then the height of the ladder face.
    face = post(
        k,
        [
            (-8, 35, 48, 81, 93, 0.7),
            (60, 41, 52, 83, 90, 0.75),
            (92, 43, 55, 82, 89, 0.85),
            (118, 46, 59, 86, 94, 1.1),
            (140, 35, 64, 93, 107, 1.8),
            (168, 29, 62, 104, 118, 2.4),
            (200, 28, 56, 107, 127, 2.8),
            (236, 32, 54, 109, 135, 3.0),
            (247, 34, 56, 108, 131, 3.0),
        ],
        (-6, 166),
        (9, 19, 28, 37, 46, 55, 64, 94, 102, 110, 136, 142, 148, 154, 160),
    )
    k.group = "Exit hatch"

    def slab(finish, corners, lift, thick=0.1, bevel=0.02):
        front = [face(v, s, lift) for s, v in corners]
        k.loft(finish, [front, [add(p, WALL.normal, -thick) for p in front]], bevel)

    slab("Enamel dark", [(0.14, 172), (0.9, 172), (0.98, 242), (0.2, 243)], 0.05)
    slab("Charred", [(0.2, 174), (0.84, 174), (0.86, 183), (0.18, 183)], 0.12, 0.1, 0.03)
    slab("Ember dim", [(0.25, 176), (0.79, 176), (0.81, 180.6), (0.23, 180.6)], 0.15, 0.03, 0.01)
    slab(
        "Cast grey",
        [(0.24, 187), (0.84, 187), (0.78, 203), (0.66, 208), (0.42, 208), (0.32, 203)],
        0.09,
        0.05,
        0.02,
    )
    slab("Charred", [(0.44, 216), (0.8, 216), (0.88, 234), (0.44, 234)], 0.09, 0.05, 0.02)
    for loop in (
        [(0.24, 187), (0.84, 187), (0.78, 203), (0.66, 208), (0.42, 208), (0.32, 203), (0.24, 187)],
        [(0.38, 235), (0.92, 233), (0.92, 235)],
    ):
        k.tube("Raw steel", [face(v, s, 0.16) for s, v in loop], 0.05, 8)
    k.group = "Center buttress"
    post(
        k,
        [
            (70, 336, 344, 360, 364, 0.7),
            (95, 336, 345, 360, 363, 0.85),
            (117, 335, 346, 361, 364, 1.1),
            (140, 323, 361, 379, 387, 2.2),
            (155, 319, 368, 390, 397, 2.8),
            (185, 317, 367, 399, 404, 3.1),
            (206, 316, 367, 402, 407, 3.2),
        ],
        (74, 153),
        (92, 98, 104, 110, 122, 128, 134, 140, 146),
    )
    k.group = "Starboard buttress"
    post(
        k,
        [
            (30, 548, 556, 569, 578, 0.7),
            (68, 527, 535, 548, 556, 0.8),
            (94, 505, 515, 528, 534, 0.9),
            (117, 504, 516, 529, 534, 1.1),
            (140, 497, 532, 549, 558, 2.2),
            (156, 494, 540, 559, 566, 2.8),
            (186, 491, 539, 567, 573, 3.1),
            (206, 490, 538, 570, 576, 3.2),
        ],
        (32, 154),
        (76, 84, 100, 106, 112, 124, 130, 136, 142, 148),
    )
    for name, outer in (
        ("Beacon", [(371, 162), (397, 160), (400, 203), (371, 206)]),
        ("Guidance", [(542, 174), (567, 173), (569, 205), (542, 206)]),
    ):
        k.group = name + " terminal"
        hood(k, name, outer, "Enamel dark", 0.3, 1.0)


def cargo(k):
    rng = Random(18)
    k.group = "Cargo alcove"
    k.slab("Soot", WALL, [(372, 112), (504, 112), (504, 194), (372, 194)], 0.1, 0, -4.6)
    ribs = (
        ([(470, 121), (490, 125), (497, 138), (483, 184), (467, 182), (479, 139), (473, 128)], -0.2),
        (
            [(446, 122), (468, 121), (471, 128), (477, 139), (465, 182), (452, 180), (462, 140), (457, 130)],
            -1.1,
        ),
        (
            [
                (380, 128),
                (400, 122),
                (444, 122),
                (455, 130),
                (460, 140),
                (450, 179),
                (440, 177),
                (446, 140),
                (438, 133),
                (400, 131),
                (384, 140),
            ],
            -2.2,
        ),
    )
    for quad, lift in ribs:
        k.slab("Enamel", WALL, quad, 0.7, 0.06, lift)
    k.slab(
        "Enamel dark",
        WALL,
        [(384, 140), (400, 131), (438, 133), (446, 140), (440, 177), (380, 180)],
        0.1,
        0,
        -3.4,
    )
    k.slab("Enamel dark", WALL, [(392, 116), (404, 107.6), (472, 108.6), (482, 116)], 0.2, 0.02, 0.2)
    k.slab("Charred", WALL, [(402, 114.6), (409, 109.6), (466, 110.4), (474, 114.6)], 0.05, 0.01, 0.23)
    lift = FLOOR.at(449, 186)[1]
    for u, v, w, h, turn in (
        (444, 178, 15, 13, 0.1),
        (456, 178.6, 14, 13, -0.2),
        (449, 164.6, 27, 13, 0.06),
        (585, 172, 20, 22, 0.1),
        (571, 180, 13, 13, -0.2),
    ):
        d = lift - 0.4
        x, y, z = point(u, v, d)
        w, h = w * d / FOCAL, h * d / FOCAL
        k.box("Crate", (x, y, z), (w, 0.8, h), 0.03, turn)
        for s in (-1, 1):
            k.box("Brass", (x, y - 0.02, z + s * h * 0.42), (w * 1.03, 0.84, h * 0.09), 0.012, turn)
            k.box("Brass", (x + s * w * 0.44, y - 0.02, z), (w * 0.09, 0.86, h), 0.012, turn)
        k.box("Oxide", (x + 0.1, y - 0.43, z), (w * 0.4, 0.02, h * 0.28), 0, turn)
    # A foil wrapped satellite waits on a transport frame.
    pod = facing(lift - 1.0)
    k.slab(
        "Foil",
        pod,
        [(394, 138), (399, 134), (420, 135), (433, 160), (429, 175), (404, 163), (392, 150)],
        1.1,
        0.1,
    )
    k.slab(
        "Canvas",
        pod,
        [(398, 141), (402, 138), (417, 138.6), (426, 156), (403, 153), (397, 148)],
        0.2,
        0.06,
        0.12,
    )
    for a, b in (((395, 148), (428, 160)), ((400, 137), (404, 162)), ((418, 137), (429, 174))):
        k.tube("Brass", [pod.at(*a, 0.16), pod.at(*b, 0.16)], 0.045, 8)
    k.ball("Cast grey", pod.at(412, 180, -0.2), 0.36)
    k.tube("Raw steel", [pod.at(396, 173, 0.1), pod.at(440, 175, 0.1), pod.at(464, 173, 0.1)], 0.05, 8)
    k.group = "Ceiling trusses"
    k.slab("Soot", WALL, [(420, -8), (650, -8), (650, 58), (528, 46), (424, 36)], 0.2, 0, 0.9)
    for a, b, r in (
        ((424, 37), (650, 60), 0.28),
        ((430, 24), (650, 12), 0.2),
        ((440, -6), (456, 30), 0.13),
        ((466, -6), (458, 30), 0.13),
        ((470, 30), (520, 10), 0.13),
        ((520, 10), (566, 44), 0.13),
        ((566, 44), (620, 10), 0.13),
        ((424, 8), (560, -6), 0.34),
        ((552, 24), (598, 74), 0.24),
        ((598, 74), (622, 184), 0.26),
        ((590, 78), (614, 184), 0.1),
    ):
        k.tube("Charred", [WALL.at(*a, 1.5), WALL.at(*b, 1.5)], r, 10)
    for _ in range(7):
        u, v = rng.uniform(434, 520), rng.uniform(6, 30)
        k.box("Charred", WALL.at(u, v, 1.4), (rng.uniform(0.4, 1.2), 0.4, 0.3), 0.04)


def vessels(k):
    """Pressure tanks rest in blue pipe cradles."""
    for name, near, far, radius, frame in (
        (
            "Forward tank",
            (613, 300, 11.4),
            (790, 238, 15.6),
            0.92,
            (
                ((557, 297), (553, 338)),
                ((557, 297), (575, 327), (607, 338), (636, 322)),
                ((575, 327), (589, 303)),
                ((607, 338), (606, 326)),
                ((557, 297), (590, 284), (650, 262)),
                ((636, 322), (631, 368)),
                ((636, 322), (660, 314)),
                ((553, 338), (631, 368)),
            ),
        ),
        (
            "Rear tank",
            (556, 239, 15.2),
            (790, 176, 21.0),
            0.86,
            (
                ((516, 249), (512, 294)),
                ((516, 249), (529, 268), (549, 275), (567, 262)),
                ((529, 268), (540, 254)),
                ((549, 275), (549, 262)),
                ((567, 262), (564, 294)),
                ((567, 262), (650, 239)),
                ((516, 249), (536, 241)),
                ((595, 254), (594, 280)),
                ((622, 247), (620, 268)),
                ((512, 294), (564, 294), (650, 262)),
            ),
        ),
    ):
        k.group = name
        a, b = point(*near), point(*far)
        span = add(b, a, -1)
        length = sum(c * c for c in span) ** 0.5
        ahead = tuple(c / length for c in span)
        path, radii = [], []
        for i in range(1, 9):
            t = i / 8 * pi / 2
            path.append(add(a, ahead, 0.3 * (1 - cos(t))))
            radii.append(radius * sin(t))
        path.append(b)
        radii.append(radius)
        k.tube("Tank steel", path, radii, 48)
        for d in (0.36, 1.3, 1.42, 2.5, 3.6, 3.72):
            if d < length:
                k.tube("Gunmetal", [add(a, ahead, d), add(a, ahead, d + 0.07)], radius * 1.022, 48)
        k.tube("Gunmetal", [add(a, ahead, -0.05), add(a, ahead, 0.06)], radius * 0.24, 24)
        k.tube("Cradle", [add(a, ahead, 0.38), add(a, ahead, 0.45)], radius * 1.05, 48)
        stand = facing(near[2] - radius * 0.5)
        for path in frame:
            k.tube("Cradle", [stand.at(u, v) for u, v in path], 0.032 * near[2] / 11, 10)


def rail(k):
    k.group = "Safety rail"
    path = curve(
        [(478, 512), (475, 470), (477, 446), (490, 431), (520, 419), (560, 402), (600, 385), (652, 363)], 8
    )
    line = [point(u, v, 3.0 + 1.0 * max(0, (u - 478) / 170)) for u, v in path]
    for i in range(0, len(line) - 4, 4):
        k.tube("Hazard faded" if i // 4 % 2 else "Brushed dark", line[i : i + 5], 0.078, 20)
    for a, b, d in (((507, 436), (502, 520), 3.18), ((626, 384), (606, 520), 3.86)):
        foot = facing(d)
        k.slab(
            "Oxide",
            foot,
            [(a[0] - 9, a[1]), (a[0] + 8, a[1] - 6), (b[0] + 8, b[1]), (b[0] - 8, b[1])],
            0.08,
            0.02,
        )


def keypad(k):
    """Real keys over the two square instrument faces."""
    rng = Random(3)
    k.group = "Keypad"
    plane = facing(CABINETS["Status"][2])
    quad = rect("Status")
    for i in range(5):
        for j in range(4):
            s, t = 0.06 + 0.185 * i, 0.05 + 0.115 * j
            tone = rng.choice((*["Key bone"] * 9, "Key amber", "Key amber", "Key green"))
            k.slab(tone, plane, patch(quad, s, t, s + 0.14, t + 0.085), 0.02, 0.004, 0.026)
    for s in (0.08, 0.24):
        k.slab("Key bone", plane, patch(quad, s, 0.57, s + 0.12, 0.94), 0.02, 0.006, 0.028)
    for i in range(3):
        for j in range(4):
            s, t = 0.45 + 0.175 * i, 0.55 + 0.105 * j
            tone = rng.choice((*["Key bone"] * 5, "Key amber", "Key green"))
            k.slab(tone, plane, patch(quad, s, t, s + 0.13, t + 0.075), 0.02, 0.004, 0.026)
    k.group = "Dial post"
    plane = facing(CABINETS["Power"][2])
    quad = rect("Power")
    x, y, z = plane.at(444, 219)
    for r, d, tone in ((0.092, 0.03, "Charred"), (0.08, 0.05, "Raw steel"), (0.06, 0.075, "Gunmetal")):
        k.drum(tone, (x, y - d / 2, z), r, d, "y", 0.008, 36)
    k.slab(
        "Pale stencil", plane, [(443.4, 213.6), (444.6, 213.6), (444.6, 218), (443.4, 218)], 0.004, 0, 0.078
    )
    for i in range(3):
        for j in range(4):
            s, t = 0.22 + 0.2 * i, 0.53 + 0.11 * j
            tone = rng.choice((*["Key bone"] * 5, "Key amber", "Key green"))
            k.slab(tone, plane, patch(quad, s, t, s + 0.14, t + 0.075), 0.02, 0.005, 0.026)


def podium(k):
    k.group = "Chart console"
    body = [
        (196, 215),
        (206, 206),
        (325, 186),
        (378, 185),
        (385, 193),
        (382, 239),
        (330, 254),
        (206, 284),
        (198, 271),
    ]
    k.slab("Brushed", facing(4.75), body, 1.0, 0.045)
    k.slab(
        "Brushed light",
        facing(4.72),
        [(199, 214), (207, 207), (325, 187.4), (377, 186.6), (381, 190), (326, 192), (209, 212), (201, 219)],
        0.06,
        0.02,
    )
    k.slab("Charred", facing(4.74), [(326, 192), (327, 192), (331, 253), (330, 253.4)], 0.02)
    k.slab("Charred", facing(4.73), rect("Status", 3.4), 0.06, 0.02)
    hood(k, "Map", [(222, 215.5), (305, 209.5), (317, 263), (226, 279)], "Brushed light", 0.05)
    glass(k, "Status", (0.06, 0.05), 0.02, "Charred", 0.02)
    k.group = "Dial post"
    k.slab(
        "Brushed",
        facing(4.98),
        [(431, 199), (438, 196), (468, 205), (473, 212), (464, 306), (414, 306)],
        0.5,
        0.04,
    )
    k.slab("Brushed dark", facing(4.95), [(424, 206), (466, 206), (463, 258), (421, 258)], 0.05, 0.02)
    glass(k, "Power", (0.05, 0.05), 0.02, "Brushed dark", 0.02)

    k.group = "Podium top"
    top = through((268, 317, 3.5), (205, 283, 4.55), (440, 268, 4.35))
    k.slab(
        "Brushed light",
        top,
        [(206, 283), (330, 253), (383, 239), (441, 268), (425, 277), (268, 317), (246, 311)],
        0.12,
        0.03,
    )
    k.slab("Gunmetal", top, [(212, 285), (380, 244), (384, 246), (216, 288)], 0.03, 0.008, 0.02)
    k.slab("Soot", top, [(318, 263), (356, 254), (366, 255), (340, 262)], 0.02, 0.005, 0.012)
    k.group = "Podium face"
    bay = through((268, 318, 3.48), (334, 300, 3.56), (262, 402, 3.12))
    k.slab("Brushed light", bay, [(267, 319), (334, 301.6), (362, 372), (340, 381), (263, 404)], 0.3, 0.02)
    for quad in (
        [(289, 334), (322, 325), (328, 336), (292, 350)],
        [(294, 360), (334, 348), (344, 362), (298, 377)],
    ):
        k.slab("Soot", bay, quad, 0.03, 0.006, 0.01)
        a, b, c, d = quad
        k.slab(
            "Brushed",
            bay,
            [blend(a, d, 0.42), blend(b, c, 0.42), add(c, (0, 1)), add(d, (0, 1))],
            0.08,
            0.014,
            0.07,
        )
    k.slab("Brushed", bay, [(268, 335), (285, 331), (290, 392), (264, 400)], 0.05, 0.02, 0.05)
    k.slab("Foil", facing(3.62), [(326, 296), (430, 270), (456, 346), (352, 376)], 0.2)
    k.slab("Foil", facing(3.4), [(255, 322), (276, 322), (276, 402), (255, 402)], 0.1)
    k.slab("Foil", facing(3.5), [(154, 344), (190, 318), (190, 390), (166, 386)], 0.1)

    k.group = "Port shoulder"
    k.slab(
        "Gunmetal",
        through((146, 326, 3.7), (192, 288, 4.3), (162, 350, 3.45)),
        [(145, 326), (188, 290), (190, 316), (162, 348)],
        0.1,
        0.02,
    )
    k.slab(
        "Brushed",
        through((190, 290, 4.2), (222, 308, 3.6), (184, 320, 3.4)),
        [(187, 291), (205, 290), (223, 308), (210, 319), (183, 320)],
        0.1,
        0.03,
    )
    k.slab(
        "Gunmetal",
        through((205, 284, 4.4), (268, 316, 3.45), (222, 308, 3.55)),
        [(203, 283), (212, 284), (268, 312), (268, 322), (222, 310), (204, 292)],
        0.1,
        0.02,
    )
    blade = through((114, 274, 4.5), (172, 374, 3.05), (146, 400, 3.02))
    k.slab(
        "Brushed",
        blade,
        [(109, 277), (120, 281), (168, 374), (166, 388), (154, 397), (146, 400), (138, 388), (116, 330)],
        0.07,
        0.02,
    )
    k.slab(
        "Brushed light",
        blade,
        [(109, 276), (114, 273.6), (122, 279), (173, 372), (168, 380), (118, 285)],
        0.12,
        0.03,
        0.05,
    )
    k.group = "Starboard shoulder"
    wing = through((428, 276, 3.35), (492, 292, 3.75), (464, 362, 3.15))
    k.slab(
        "Brushed", wing, [(427, 277), (436, 276), (491, 291), (488, 338), (462, 358), (453, 350)], 0.12, 0.03
    )
    k.slab(
        "Brushed light",
        through((428, 275, 3.35), (492, 290, 3.75), (442, 267, 3.8)),
        [(427, 275), (441, 267.6), (496, 283), (491, 291)],
        0.1,
        0.025,
    )
    k.slab(
        "Charred",
        through((491, 291, 3.74), (497, 284, 4.0), (488, 338, 3.7)),
        [(491, 291), (497, 284), (494, 330), (488, 339)],
        0.06,
        0.01,
    )

    k.group = "Contracts station"
    body = [(355, 298), (363, 289), (420, 277), (430, 282), (449, 344), (441, 353), (372, 371), (361, 364)]
    k.slab("Brushed", facing(3.1), body, 0.42, 0.04)
    hood(k, "Contracts", [(356, 290), (423, 278), (449, 349), (355, 367)], "Brushed light", 0.07)
    k.group = "Pilot station"
    body = [
        (168, 340),
        (182, 321),
        (194, 316),
        (255, 317),
        (268, 330),
        (268, 346),
        (262, 438),
        (250, 477),
        (188, 475),
        (166, 430),
    ]
    k.slab("Brushed", facing(2.95), body, 0.46, 0.05)
    k.slab(
        "Brushed light",
        facing(2.9),
        [(172, 337), (187, 320), (253, 320), (264, 334), (262, 338), (174, 339)],
        0.06,
        0.025,
    )
    hood(k, "Pilot", [(172, 333), (263, 332), (263, 433), (168, 430)], "Brushed light", 0.06)
    k.slab("Brushed dark", facing(2.9), [(174, 434), (260, 436), (251, 470), (186, 468)], 0.05, 0.025)
    k.slab("Soot", facing(2.88), [(191, 444), (238, 446), (236, 460), (193, 459)], 0.03, 0.01)
    k.slab("Brushed", facing(2.86), [(196, 453), (234, 454), (233, 461), (195, 460)], 0.05, 0.012)
    for u, v in ((180, 326), (257, 327), (172, 428), (262, 430)):
        k.ball("Gunmetal", point(u, v, 2.9), 0.016, 10)

    k.group = "Podium ledge"
    lead = through((262, 405, 2.98), (464, 345, 3.24), (262, 432, 2.96))
    k.slab(
        "Brushed light",
        through((262, 402, 3.02), (464, 344, 3.28), (262, 410, 2.98)),
        [(256, 400), (456, 338.6), (468, 347), (258, 411)],
        0.05,
        0.012,
    )
    k.slab("Charred", lead, [(262, 410), (466, 347.6), (478, 354), (470, 363), (262, 430)], 0.12, 0.02)
    k.slab(
        "Foil",
        through((262, 424, 3.06), (482, 350, 3.36), (262, 446, 3.12)),
        [(256, 424), (482, 344), (484, 366), (256, 446)],
        0.05,
    )
    k.slab(
        "Soot", facing(3.5), [(110, 410), (260, 430), (480, 356), (520, 420), (500, 520), (110, 520)], 0.05
    )
    for plane, outline, tone in (
        (
            through((330, 424, 3.1), (408, 394, 3.2), (334, 438, 3.0)),
            [(326, 424), (406, 393), (413, 404), (332, 436)],
            "Brushed dark",
        ),
        (
            through((414, 390, 3.2), (484, 366, 3.3), (420, 404, 3.1)),
            [(412, 390.6), (483, 366), (488, 377), (420, 401.6)],
            "Brushed dark",
        ),
        (
            through((262, 446, 2.98), (322, 426, 3.08), (262, 460, 2.9)),
            [(258, 446), (321, 426), (328, 438), (258, 462)],
            "Brushed dark",
        ),
        (
            through((356, 437, 3.05), (402, 420, 3.12), (372, 500, 2.7)),
            [(356, 437), (401, 420), (434, 510), (366, 510)],
            "Gunmetal",
        ),
        (
            through((404, 437, 3.1), (432, 428, 3.15), (440, 500, 2.8)),
            [(410, 437), (431, 428), (462, 510), (440, 510)],
            "Gunmetal",
        ),
        (
            through((438, 402, 3.15), (470, 390, 3.2), (470, 480, 2.8)),
            [(430, 424), (438, 402), (470, 390), (476, 404), (492, 470), (466, 476)],
            "Gunmetal",
        ),
        (
            through((476, 392, 3.3), (520, 412, 3.4), (486, 428, 3.1)),
            [(478, 386), (524, 411), (486, 430)],
            "Brushed dark",
        ),
        (
            through((262, 470, 2.9), (346, 440, 3.0), (262, 500, 2.75)),
            [(256, 474), (346, 444), (362, 510), (256, 510)],
            "Gunmetal",
        ),
        (
            through((102, 416, 3.4), (160, 396, 3.3), (120, 500, 3.0)),
            [(101, 416), (124, 402), (112, 470), (116, 510)],
            "Charred",
        ),
        (
            through((118, 480, 3.0), (160, 420, 3.2), (188, 480, 2.98)),
            [(118, 482), (160, 419), (186, 470), (190, 510), (118, 510)],
            "Brushed dark",
        ),
        (
            through((160, 384, 3.2), (178, 380, 3.1), (166, 430, 3.0)),
            [(161, 384), (176, 379), (176, 432), (164, 420)],
            "Gunmetal",
        ),
    ):
        k.slab(tone, plane, outline, 0.06, 0.02)


def canopy(k):
    """The suspended display cluster over the podium."""
    k.group = "Suspended displays"
    front, rear = facing(5.36), facing(5.7)
    k.slab("Soot", facing(5.95), [(200, -8), (430, -8), (430, 82), (212, 82)], 0.3)
    for sheet in (
        [(203, -8), (231, -8), (231, 14), (216, 18)],
        [(260, -8), (308, -8), (308, 18), (266, 18)],
        [(336, -8), (380, -8), (374, 24), (338, 24)],
        [(394, -8), (428, -8), (427, 30), (396, 30)],
    ):
        k.slab("Foil", rear, sheet, 0.1)
    for baffle, plinth in (
        ([(230, -8), (262, -8), (264, 56), (234, 58)], [(228, 58), (263, 57), (268, 78), (238, 80)]),
        (
            [(308, -8), (338, -8), (336, 60), (320, 61), (317, 14)],
            [(319, 61), (337, 60), (336, 78), (319, 78)],
        ),
        (
            [(377, -8), (397, 3), (393, 32), (389, 36), (389, 64), (376, 63), (367, 18)],
            [(375, 63), (389, 64), (389, 80), (373, 79)],
        ),
    ):
        k.slab("Brushed", front, baffle, 0.5, 0.05)
        k.slab("Charred", front, plinth, 0.4, 0.02, -0.06)
    for cowl in (
        [(266, 14), (310, 14), (319, 26), (318, 80), (266, 80)],
        [(339, 20), (368, 20), (376, 33), (374, 78), (339, 78)],
        [(394, 25), (423, 26), (433, 40), (430, 82), (389, 82)],
    ):
        k.slab("Brushed dark", facing(5.38), cowl, 0.5, 0.05)
    hood(k, "News", [(265, 22), (315, 24), (318, 79), (265, 78)], "Brushed dark", 0.05)
    hood(k, "Traffic", [(338.5, 28), (373, 29), (375, 77), (338, 77)], "Brushed dark", 0.05)
    hood(k, "Settings", [(388, 33), (431, 34), (432, 82), (388, 81)], "Brushed dark", 0.05)
    # Two outer pods turn away from the podium.
    for pod, shine in (
        (
            [(190, 29), (198, 26), (206, 64), (205, 81), (190, 80), (184, 60), (185, 43)],
            [(190, 42), (194, 41), (197, 70), (192, 74)],
        ),
        (
            [(205, 34), (213, 17), (223, 17), (229, 58), (231, 76), (214, 77), (205, 64)],
            [(209, 42), (214, 30), (216, 52), (212, 70), (207, 66)],
        ),
    ):
        k.slab("Brushed", facing(5.5), pod, 0.4, 0.05)
        k.slab("Soot", facing(5.46), shrink(pod, 3.6), 0.05, 0.02)
        k.slab("Raw steel", facing(5.44), shine, 0.03, 0.01)
    k.slab(
        "Brushed", facing(5.6), [(192, -8), (206, -8), (221, 14), (207, 28), (200, 62), (195, 30)], 0.3, 0.04
    )
    k.slab(
        "Brushed", facing(5.42), [(423, 9), (434, 14), (435, 58), (430, 82), (433, 42), (423, 24)], 0.3, 0.02
    )
    for v, r in ((84, 0.036), (89, 0.026)):
        k.tube(
            "Gunmetal",
            [point(u, v + dv, 5.3) for u, dv in ((195, 3.6), (232, 0.8), (300, 0), (372, 0.4), (424, 2.4))],
            r,
            12,
        )
    for u in (199, 232, 268, 306, 338, 366, 392, 421):
        k.box("Charred", point(u, 84, 5.34), (0.07, 0.16, 0.16), 0.014)
    lamps(k, facing(5.3), [(206, 82), (228, 81), (228, 84.6), (206, 85.6)], 0.05, "Tube dim", ((0.1, 0.9),))


def departures():
    kit = Set()
    for part in (deck, pits, panels, hangar, buttresses, cargo, vessels, rail, podium, keypad, canopy):
        part(kit)
    return kit

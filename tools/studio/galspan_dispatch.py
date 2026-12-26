"""GalSpan dispatch hall. An original steel drum set for a fixed camera.

The hall keeps the layout that players know: a ring of leaning terminals under
a projected chart, a suspended instrument pod, louvred upper walls with slit
ports, a chevroned hangar door and a warm service trench below the deck. Every
part is modeled here, and no retail artwork is used.
"""

from math import cos, pi, sin, tau
from random import Random

from .fittings import bead, face, heavens, keyboard, oval, rivets, rod
from .galspan_room import rounded
from .sightline import FLOOR, Set, add, blend, curve, facing, patch, point, shrink, through, upright

# Corners of the live glass, clockwise from the top left, in the 640 by 480
# station layout. Each display stays dark until the game draws on it.
SCREENS = {
    "Contracts": ((148, 273), (193, 272), (188, 336), (149, 336)),
    "Pilot": ((243, 305), (281, 306), (282, 361), (243, 360)),
    "Network": ((276, 61), (302, 59), (306, 87), (281, 90)),
    "News": ((557, 309), (581, 309), (582, 332), (559, 333)),
}
SIGNS = ()

PORT = upright(FLOOR.at(-160, 385), FLOOR.at(225, 371))
STAR = upright(FLOOR.at(320, 370), FLOOR.at(790, 386))
# The ring of terminals leans back toward its axis.
TRADE = through((90, 468, 4.5), (208, 472, 4.45), (170, 260, 4.82))
CREW = through((212, 468, 4.48), (318, 456, 4.72), (260, 287, 4.8))
EAST = through((330, 457, 4.74), (364, 441, 5.3), (320, 275, 5.05))
WEST = through((88, 462, 4.55), (52, 446, 5.2), (110, 290, 5.1))
AXIS = (point(215, 206, 5.75)[0], 5.75)
GLOBE = point(228.5, 197, 5.7)
# Warm service lamps in the corner shafts: column, row, depth, width, lean
LAMPS = (
    (272, 122, 8.2, 7, 0),
    (272, 138, 8.2, 7, 0),
    (272, 154, 8.2, 7, 0),
    (274, 171, 8.2, 6, 0),
    (609, 43.5, 5.9, 6.5, -3.2),
    (622, 62.5, 5.9, 6.5, -3.2),
    (633, 83, 5.9, 6, -2.4),
)


def ribbon(k, finish, plane, path, width, thick=0.08, bevel=0.012, lift=0.04):
    """A band of constant height that follows a sloping line on a wall."""
    top = [plane.at(u, v, lift) for u, v in path]
    low = [plane.at(u, v + width, lift) for u, v in path]
    k.skin(finish, top, low, tuple(-c * thick for c in plane.normal), bevel)


def louvre(k, plane, quad, rows=8):
    """A deep exhaust with canted steel blades."""
    mouth = rounded(quad, 0.09)
    k.slab("Void", plane, mouth, 0.02, 0, 0.012)
    k.frame(
        "Drum wall", plane, rounded(patch(quad, -0.03, -0.02, 1.03, 1.02), 0.09), mouth, 0.03, 0.006, 0.026
    )
    for i in range(rows):
        t = (i + 0.75) / (rows + 0.6)
        a, b = blend(quad[0], quad[3], t), blend(quad[1], quad[2], t)
        a, b = blend(a, b, 0.03), blend(a, b, 0.97)
        front = [plane.at(*p, 0.045) for p in (a, b)]
        rear = [plane.at(p[0], p[1] - 3.2, 0.014) for p in (a, b)]
        k.skin("Blade", front, rear, (0, 0, -0.012), 0.002)
        k.slab("Blade edge", plane, [a, b, add(b, (0, 0.9)), add(a, (0, 0.9))], 0.012, 0.002, 0.047)


def hazard(k, plane, quad, count, lift=0.05):
    """A riveted warning strip in worn yellow and black."""
    k.slab("Drum hazard black", plane, quad, 0.02, 0.004, lift)
    for i in range(count):
        s = (i + 0.08) / count
        a = patch(quad, s, 0.06, s + 0.5 / count, 0.94)
        lean = (quad[1][0] - quad[0][0]) / count * 0.32
        a = [add(a[0], (-lean, 0)), add(a[1], (-lean, 0)), add(a[2], (lean, 0)), add(a[3], (lean, 0))]
        k.slab("Drum hazard", plane, a, 0.004, 0, lift + 0.004)


def arrows(k, plane, spots):
    """Faded red handling marks between the exhausts."""
    for u, v, s in spots:
        for flip in (1, -1):
            w = v + 8.5 * (flip < 0)
            shape = [(-4, 0), (0, -4.4), (4, 0), (2, 0), (2, 3.4), (-2, 3.4), (-2, 0)]
            shape = [(u + p * 0.95 + s * (w - v) * 0.2, w + 2 + q * flip) for p, q in shape]
            k.slab("Red ghost", plane, shape, 0.002, 0, 0.012)


def cove(k, plane, edge, foot, joints, step):
    """Stepped ceiling panels over one wall, split by black ribs."""
    k.slab("Drum charcoal", plane, [*edge, *foot[::-1]], 0.2, 0, 0.1)
    ribbon(k, "Drum trim", plane, edge, 3.6, 0.1, 0.012, 0.2)
    for a, b in joints:
        k.slab(
            "Void",
            plane,
            [add(a, (-1.5, -1.5)), add(a, (1.5, -1.5)), add(b, (1.2, 0)), add(b, (-1.2, 0))],
            0.04,
            0,
            0.215,
        )
    ribbon(k, "Void", plane, foot, step, 0.05, 0, 0.13)
    ribbon(k, "Drum charcoal", plane, [add(p, (0, step)) for p in foot], step * 1.5, 0.2, 0.01, 0.2)


def upper(k):
    """Ports, warning strips and exhausts ring the upper drum."""
    k.group = "Port cove"
    edge = [
        (-160, -96),
        (-70, -52),
        (0, -18),
        (42, 0),
        (68, 11.4),
        (97, 22.4),
        (125, 31.6),
        (151, 39.4),
        (177, 45.6),
        (203, 50.6),
    ]
    foot = [
        (-190, -30),
        (-98, 4),
        (-22, 26),
        (20, 41),
        (51, 53),
        (83, 64),
        (113, 73),
        (142, 80),
        (170, 86),
        (198, 91),
    ]
    cove(k, PORT, edge, foot, list(zip(edge, foot))[1:], 7)
    glow = [
        (-160, -190),
        (170, -8),
        (222, 9),
        (256, 17),
        (256, 42),
        (210, 37),
        (176, 30),
        (130, 18),
        (85, 0),
        (-160, -124),
    ]
    k.slab("Drum bright", PORT, glow, 0.2, 0.01, 0.26)
    k.slab(
        "Drum charcoal",
        PORT,
        [(-160, -124), (85, 0), (176, 30), (204, 36), (204, 50), (125, 31), (42, 0), (-160, -96)],
        0.1,
        0.01,
        0.12,
    )
    k.slab("Drum pale", PORT, [(160, -8), (172, -8), (180, 28.4), (176, 29.6)], 0.02, 0, 0.265)
    k.group = "Starboard cove"
    edge = [
        (361, 52.6),
        (386, 46.4),
        (410, 40),
        (434, 32.4),
        (459, 23),
        (485, 12.6),
        (530, -8),
        (640, -62),
        (800, -150),
    ]
    foot = [
        (372, 90.6),
        (397, 85.4),
        (424, 79),
        (452, 72),
        (480, 64),
        (511, 53),
        (560, 34),
        (680, -14),
        (840, -90),
    ]
    cove(k, STAR, edge, foot, list(zip(edge, foot))[1:], 7)
    glow = [(343, 38.6), (400, 27), (440, 14), (476, 0), (560, -34), (560, -70), (440, -14), (357, 8)]
    k.slab("Drum bright", STAR, glow, 0.2, 0.01, 0.26)
    ribbon(k, "Void", STAR, [(355, 18.4), (400, 9.6), (440, -3), (520, -30)], 3.4, 0.02, 0, 0.27)
    ribbon(k, "Cove lamp", STAR, [(352, 22.4), (400, 13.2), (440, 0.4), (520, -26)], 4.2, 0.02, 0, 0.275)
    k.slab(
        "Drum charcoal",
        STAR,
        [(343, 38), (400, 27), (476, 0), (520, -18), (530, -8), (459, 23), (386, 46), (352, 55)],
        0.1,
        0.01,
        0.12,
    )

    k.group = "Port gallery"
    # Openings are cut as a frame around each slit port.
    slit = [(-150, 53), (182, 127.8), (178.4, 141), (-150, 74)]
    recess = [(-160, 48), (191, 128), (182, 145), (-160, 78)]
    k.frame("Drum wall", PORT, [(-190, 28), (216, 121), (216, 171), (-190, 108)], recess, 0.3, 0.02, 0.03)
    k.frame("Void", PORT, patch(recess, -0.02, -0.1, 1.02, 1.1), slit, 0.05, 0, -0.16)
    ribbon(k, "Void", PORT, [(-190, 22), (0, 64), (70, 80), (130, 93), (216, 115)], 6, 0.06, 0, 0.05)
    ribbon(
        k, "Drum trim", PORT, [(-190, 27), (5, 70), (70, 84), (130, 97), (216, 120.6)], 4.4, 0.14, 0.02, 0.14
    )
    ribbon(
        k,
        "Drum trim",
        PORT,
        [(-190, 97), (0, 129), (60, 140.4), (160, 156.4), (216, 166)],
        3.2,
        0.12,
        0.016,
        0.12,
    )
    hazard(k, PORT, [(60, 92), (132, 108), (130, 113), (64, 98)], 4)
    hazard(k, PORT, [(55, 130), (124, 143), (123, 148), (56, 135)], 4)
    hazard(k, PORT, [(-110, 98), (-50, 109), (-52, 114), (-110, 103)], 4)
    k.group = "Port exhausts"
    k.slab(
        "Drum wall", PORT, [(-190, 100), (0, 131), (216, 168), (216, 236), (0, 212), (-190, 190)], 0.2, 0, 0
    )
    for quad in (
        [(-172, 114), (-128, 121), (-140, 178), (-186, 172)],
        [(-98, 126), (-52, 134), (-64, 190), (-112, 184)],
        [(-20, 139), (37, 151), (28, 200), (-30, 193.6)],
        [(63, 155), (110, 163), (98, 210), (56, 203.6)],
        [(133, 166.4), (175, 175), (158, 218), (122, 213)],
        [(196, 178), (232, 184), (222, 226), (184, 221)],
    ):
        louvre(k, PORT, quad)
    arrows(k, PORT, ((47, 163, -1), (118, 176, -1), (179, 186, -1), (-36, 152, -1)))
    ribbon(
        k,
        "Drum trim",
        PORT,
        [(-190, 180), (0, 198), (60, 205.4), (140, 215.6), (216, 225)],
        5,
        0.16,
        0.02,
        0.16,
    )
    ribbon(k, "Void", PORT, [(-190, 186), (0, 204), (60, 211), (140, 221), (228, 231)], 13, 0.05, 0, 0.06)

    k.group = "Starboard gallery"
    slit = [(354, 128), (532, 91.6), (533, 108.6), (359, 142)]
    recess = [(344, 130), (539, 90), (539, 112), (357, 147.4)]
    outer = [(326, 121), (585, 64), (590, 124), (322, 174)]
    k.frame("Drum wall", STAR, outer, recess, 0.3, 0.02, 0.03)
    k.slab("Drum wall", STAR, [(585, 64), (800, 14), (800, 84), (590, 124)], 0.3, 0.02, 0.03)
    k.frame("Void", STAR, patch(recess, -0.05, -0.1, 1.05, 1.1), slit, 0.05, 0, -0.16)
    ribbon(k, "Void", STAR, [(326, 115), (400, 98), (470, 81), (540, 66), (800, 8)], 6, 0.06, 0, 0.05)
    ribbon(
        k,
        "Drum trim",
        STAR,
        [(334, 118), (400, 103), (470, 86.6), (540, 71), (582, 62.6), (800, 14)],
        4.6,
        0.14,
        0.02,
        0.14,
    )
    ribbon(
        k,
        "Drum trim",
        STAR,
        [(322, 173), (380, 159.6), (430, 151.4), (500, 138), (590, 122), (800, 80)],
        3.2,
        0.12,
        0.016,
        0.12,
    )
    hazard(k, STAR, [(399, 109.6), (463, 96), (463, 101), (402, 115)], 4)
    hazard(k, STAR, [(410, 145), (470, 134), (469, 139), (412, 150)], 4)
    hazard(k, STAR, [(660, 80), (730, 66), (730, 71), (661, 85)], 4)
    k.group = "Starboard exhausts"
    k.slab(
        "Drum wall", STAR, [(322, 176), (590, 125), (800, 84), (800, 172), (615, 196), (322, 234)], 0.2, 0, 0
    )
    for quad in (
        [(320, 183), (346, 178), (360, 220), (330, 224.6)],
        [(365, 175), (403, 168.4), (414, 214), (382, 218.4)],
        [(423, 166), (466, 159), (474, 206), (437, 211)],
        [(489, 157), (535, 148), (541, 200), (500, 204.4)],
        [(562, 143.4), (612, 134), (616, 190), (569, 196)],
        [(640, 128), (692, 118), (698, 176), (646, 184)],
        [(716, 113), (770, 103), (776, 166), (722, 174)],
    ):
        louvre(k, STAR, quad)
    arrows(k, STAR, ((358, 187, 1), (417, 180, 1), (480, 171, 1), (550, 161, 1), (628, 152, 1)))
    ribbon(
        k,
        "Drum trim",
        STAR,
        [(322, 228), (430, 212.6), (540, 198.6), (616, 190), (800, 170)],
        5,
        0.16,
        0.02,
        0.16,
    )
    ribbon(k, "Void", STAR, [(320, 234), (430, 218.6), (540, 204), (640, 194), (800, 176)], 15, 0.05, 0, 0.06)


def slot(k, plane, quad):
    """A flush service light with a black upper lip."""
    k.slab("Void", plane, patch(quad, -0.03, -0.7, 1.03, 1.05), 0.02, 0, 0.044)
    k.slab("Slot lamp", plane, quad, 0.02, 0.004, 0.05)


def lower(k):
    """Pale bulkheads carry the exit and the hangar door."""
    k.group = "Port bulkhead"
    shell = [
        (-190, 202),
        (0, 215),
        (60, 221),
        (140, 230),
        (196, 236),
        (214, 242),
        (225, 256),
        (238, 380),
        (-190, 392),
    ]
    k.slab("Drum panel", PORT, shell, 0.4, 0.05, 0.02)
    ribbon(k, "Void", PORT, [(-190, 238), (0, 248), (70, 253), (150, 261)], 3.4, 0.02, 0, 0.026)
    ribbon(k, "Drum wall", PORT, [(-190, 241), (0, 251), (70, 256), (150, 264)], 9, 0.03, 0.01, 0.034)
    k.slab("Drum shade", PORT, [(162.4, 233), (165, 233.4), (169, 258), (166.4, 258)], 0.02, 0, 0.026)
    k.slab(
        "Drum shade",
        PORT,
        [(-190, 204), (0, 217), (46, 222), (36, 234), (0, 238), (-190, 230)],
        0.01,
        0,
        0.024,
    )
    slot(k, PORT, [(42, 235), (106, 242), (103, 245), (45, 238.6)])
    slot(k, PORT, [(44, 270), (98, 274.4), (95, 277.4), (40, 273.6)])
    slot(k, PORT, [(-98, 226), (-34, 230), (-36, 233), (-95, 229.4)])
    k.group = "Exit hatch"
    for shift in (0, -96):
        frame = [(18 + shift, 306), (58 + shift, 306), (52 + shift, 377), (9 + shift, 379)]
        k.slab("Void", PORT, frame, 0.03, 0.01, 0.026)
        leaf = [(22 + shift, 310), (54.6 + shift, 310), (49.6 + shift, 374), (12.6 + shift, 376)]
        k.slab("Hatch grey", PORT, leaf, 0.04, 0.012, 0.045)
        for i in range(5):
            # Pressed diagonal ribs stand proud of the leaf.
            v = 322 + i * 13
            a, b = (20.4 + shift - i * 1.5, v + 12), (50 + shift - i * 0.9, v - 6)
            k.slab("Hatch rib", PORT, [a, b, add(b, (-0.3, 4.6)), add(a, (-0.3, 4.6))], 0.03, 0.01, 0.058)
    k.slab("Void", PORT, [(76, 308), (100, 308), (100, 378), (72, 378)], 0.03, 0.01, 0.026)
    k.slab("Hatch grey", PORT, [(80, 312), (100, 312), (100, 376), (76, 376)], 0.04, 0.012, 0.045)
    k.slab("Drum charcoal", PORT, [(23, 293), (54, 293), (54, 305), (23, 305)], 0.1, 0.02, 0.1)
    k.slab("Exit beacon", PORT, [(26, 295.6), (51.4, 295.6), (51.4, 302.4), (26, 302.4)], 0.04, 0.02, 0.13)

    k.group = "Starboard bulkhead"
    shell = [
        (318, 262),
        (322, 248),
        (333, 239),
        (350, 236),
        (470, 222),
        (620, 207),
        (632, 209),
        (639, 220),
        (660, 386),
        (341, 374),
        (343, 330),
    ]
    k.slab("Drum panel", STAR, shell, 0.4, 0.05, 0.02)
    k.slab("Drum shade", STAR, [(374, 234.6), (376.4, 234), (371.4, 260), (369, 260)], 0.02, 0, 0.026)
    k.slab("Drum shade", STAR, [(550.6, 214), (554.6, 213.6), (557, 243), (553, 243.6)], 0.02, 0, 0.026)
    k.slab("Drum shade", STAR, oval(622, 207, 13, 9, 24, 0, pi), 0.01, 0, 0.024)
    outline = [
        (343, 340),
        (344, 306),
        (357, 270),
        (367, 263),
        (380, 261),
        (563, 248.4),
        (573, 252),
        (579, 262),
        (597, 306),
        (602, 380),
    ]
    inner = [
        (349, 340),
        (354, 300),
        (363, 275),
        (371, 269),
        (382, 267),
        (559, 256),
        (566, 259),
        (571, 267),
        (588, 308),
        (593, 380),
    ]
    a, b = [STAR.at(u, v, 0.05) for u, v in outline], [STAR.at(u, v, 0.026) for u, v in inner]
    k.skin("Drum shade", a, b, (0, 0.02, 0))
    for p, q in zip(outline, outline[1:]):
        a, b = STAR.at(*p, 0.045), STAR.at(*q, 0.045)
        k.beam("Void", a, b, 0.022, 0.022)
    slot(k, STAR, [(428, 243), (487, 237.6), (484, 241), (430.6, 246.4)])
    slot(k, STAR, [(436, 270), (482, 267.4), (484.6, 270.4), (433, 273.6)])
    for u, v, r in ((372.6, 278, 0.135), (554.6, 267, 0.14)):
        x, y, z = STAR.at(u, v, 0.06)
        k.lathe("Drum trim", (x, y, z), "y", [(-0.08, r), (0.06, r * 1.1)], 40, 0.006, False)
        k.lathe("Void", (x, y - 0.082, z), "y", [(-0.004, r * 0.82), (0.0, r * 0.82)], 40, 0, False)
        for s in (0.86, 0.46):
            k.ring("Chrome trim", (x, y - 0.09, z), r * s, r * (s - 0.1), 0.016, "y", 0.002, 40)
        for i in range(4):
            c, s = cos(pi * (i + 0.5) / 2), sin(pi * (i + 0.5) / 2)
            k.beam(
                "Chrome trim",
                (x + r * 0.4 * c, y - 0.09, z + r * 0.4 * s),
                (x + r * 0.8 * c, y - 0.09, z + r * 0.8 * s),
                0.014,
                0.014,
            )

    k.group = "Hangar door"
    outer = rounded([(388, 292), (533, 284), (553, 378), (391, 374)], 0.06, 4)
    inner = rounded([(397, 304), (524, 298.6), (541, 378), (398, 374)], 0.05, 4)
    k.frame("Void", STAR, outer, inner, 0.1, 0.01, 0.05)
    k.slab("Hangar steel", STAR, [(397, 302), (526, 297), (545, 378), (398, 374)], 0.05, 0.01, 0.035)
    k.slab("Drum shade", STAR, [(398, 304), (525, 299), (528, 312), (398, 316)], 0.01, 0, 0.04)
    score = [(400, 343), (538, 344)]
    k.slab("Void", STAR, [*score, add(score[1], (0, 0.7)), add(score[0], (0, 0.7))], 0.004, 0, 0.041)
    k.slab("Badge blue", STAR, oval(464, 316, 9.4, 8, 40), 0.03, 0.008, 0.075)
    for s in (-1, 1):
        horn = [(7, -8), (11, -7), (14.6, -1), (14.4, 4), (11, 8), (5, 9), (8.6, 6), (11, 1), (10.4, -4)]
        k.slab("Drum shade", STAR, [(464 + s * u, 317 + v) for u, v in horn], 0.03, 0.006, 0.065)
    sign = [(423.6, 334.4), (511, 334.4), (467, 368)]
    k.slab("Olive paint", STAR, sign, 0.004, 0, 0.044)
    k.stripes("Drum hazard", STAR, sign, 19.6, 0.44, (1, 0.05), 0.049, -0.55)
    k.slab("Hull light", STAR, [(452, 358.6), (480, 358.6), (480, 359.4), (452, 359.4)], 0.004, 0, 0.055)

    k.group = "Query monitor"
    shell = [(552, 305), (583, 304.6), (588, 311), (589, 338), (584, 341), (556, 341), (553, 336)]
    k.slab("Pod grey", STAR, shell, 0.14, 0.02, 0.2)
    glass = SCREENS["News"]
    k.frame("Charred", STAR, patch(glass, -0.12, -0.1, 1.12, 1.1), glass, 0.05, 0.006, 0.23)
    k.slab("Screen", STAR, glass, 0.01, 0, 0.206)
    k.slab(
        "Charred",
        STAR,
        [(584, 306), (593, 309), (597, 342), (598, 376), (593, 378), (589, 338)],
        0.1,
        0.03,
        0.1,
    )
    for i in range(9):
        k.tube("Ash", [STAR.at(588, 309 + i * 3.4, 0.2), STAR.at(594, 311 + i * 3.4, 0.16)], 0.012, 8)
    x, y, z = STAR.at(564, 347.6, 0.1)
    k.lathe("Charred", (x, y, z), "y", [(-0.06, 0.095), (0.06, 0.11)], 32, 0.004, False)
    k.ball("Hull white", (x, y - 0.06, z), 0.068, 24)
    k.slab("Pip orange", STAR, oval(562.2, 347.4, 3.1, 4.6, 20), 0.01, 0.002, 0.234)
    k.tube(
        "Charred", [STAR.at(u, v, 0.14) for u, v in curve([(569, 348), (576, 350), (579, 357)], 6)], 0.022, 10
    )
    k.slab("Hull light", STAR, [(574, 356), (583, 356), (584, 364), (574, 364)], 0.12, 0.02, 0.2)
    hose = curve([(579, 363), (580, 370), (580.6, 380)], 14)
    k.tube("Charred", [STAR.at(u, v, 0.13) for u, v in hose], 0.05, 14, 0.2)

    k.group = "Starboard cabinet"
    k.slab("Drum panel", STAR, [(640, 214), (800, 200), (800, 392), (652, 386)], 0.4, 0.05, 0.03)
    k.slab("Void", STAR, [(609.6, 268), (628, 267), (646, 386), (621, 385)], 0.02, 0, 0.026)
    k.slab("Drum shade", STAR, [(612, 270), (627, 269.4), (643, 386), (624, 385)], 0.03, 0.01, 0.036)
    k.slab("Pod grey", STAR, [(614.6, 316), (627, 316), (629, 332), (617, 332)], 0.08, 0.015, 0.09)
    k.slab(
        "Tube dim", STAR, [(616.4, 320.4), (620.4, 320.4), (621.4, 328.6), (617.4, 328.6)], 0.02, 0.005, 0.11
    )
    slot(k, STAR, [(672, 224), (734, 218), (732, 221.4), (675, 227.4)])
    k.slab("Void", STAR, [(676, 262), (770, 254), (782, 380), (690, 377)], 0.02, 0, 0.036)
    k.slab("Hatch grey", STAR, [(680, 266), (766, 258.6), (777, 379), (694, 376)], 0.03, 0.01, 0.05)


def hoses(k):
    """Ribbed lines, valve clusters and amber lamps fill the corner shafts."""
    rng = Random(12)
    k.group = "Corner shaft"
    k.slab("Oil black", facing(8.9), [(196, -80), (360, -80), (360, 380), (196, 380)], 0.1)
    for tone, d, quad in (
        ("Drum charcoal", 8.7, [(228, 44), (262, 44), (262, 260), (232, 260)]),
        ("Shaft amber", 8.75, [(204, 37), (256, 42), (256, 70), (204, 60)]),
        ("Drum charcoal", 8.5, [(255, 88), (290, 100), (292, 262), (262, 262)]),
        ("Ash dark", 8.4, [(284, 160), (296, 158), (300, 262), (284, 262)]),
        ("Drum charcoal", 8.3, [(326, 120), (340, 118), (350, 236), (322, 246)]),
        ("Drum charcoal", 8.45, [(260, 248), (276, 248), (276, 268), (260, 268)]),
        ("Drum charcoal", 8.45, [(278, 248), (292, 248), (292, 268), (278, 268)]),
        ("Ash dark", 8.2, [(266, 222), (284, 224), (282, 240), (272, 242)]),
    ):
        k.slab(tone, facing(d), quad, 0.2, 0.03)
    for u0, v0, u1, v1, r in (
        (229.6, 76, 231.6, 262, 0.05),
        (238, 80, 239, 262, 0.036),
        (246, 82, 247, 262, 0.05),
        (298, 96, 299, 262, 0.05),
        (307, 128, 306, 262, 0.04),
        (315, 128, 314, 262, 0.05),
        (320, 172, 319, 262, 0.034),
        (242, 262, 243, 300, 0.07),
    ):
        path = [point(u0 + (u1 - u0) * i / 90, v0 + (v1 - v0) * i / 90, 7.6) for i in range(91)]
        k.tube("Hose steel", path, r, 14, 0.24)
        k.tube("Charred", [path[0], path[3]], r * 1.25, 16)
    k.tube("Ash", [point(204, 61, 7.7), point(258, 65, 7.7)], 0.03, 10)
    k.tube("Ash", [point(204, 65, 7.7), point(258, 69, 7.7)], 0.03, 10)

    def cluster(u, v, d, r):
        """A valve wheel with bolted blocks around it."""
        x, y, z = point(u, v, d)
        k.ring("Ash dark", (x, y, z), r, r * 0.72, 0.1, "y", 0.01, 32)
        k.drum("Charred", (x, y - 0.03, z), r * 0.42, 0.12, "y", 0.01, 24)
        for i in range(8):
            c, s = cos(tau * i / 8), sin(tau * i / 8)
            k.beam(
                "Ash",
                (x + r * 0.4 * c, y, z + r * 0.4 * s),
                (x + r * 0.8 * c, y, z + r * 0.8 * s),
                0.022,
                0.03,
            )
        for _ in range(7):
            a = rng.uniform(0, tau)
            at = (x + r * 1.15 * cos(a), y + rng.uniform(-0.05, 0.1), z + r * 1.15 * sin(a))
            size = (rng.uniform(0.06, 0.16), 0.12, rng.uniform(0.05, 0.14))
            k.box(rng.choice(("Charred", "Ash dark", "Pod grey", "Ash")), at, size, 0.012)

    cluster(212, 61, 7.5, 0.17)
    cluster(16, -2, 6.0, 0.2)
    cluster(497, 14, 6.2, 0.13)
    for u, w in ((210, 1.4), (215, 1.4)):
        k.tube("Hull", [point(u, 74, 7.6), point(u + 0.6, 112, 7.6)], 0.026, 10)
    for a, b in (((14, 14), (-8, 52)), ((19, 14), (-2, 52)), ((508, 24), (526, 54)), ((513, 23), (531, 53))):
        k.tube("Hull", [point(*a, 6.0), point(*b, 6.1)], 0.026, 10)
    k.slab("Shaft amber", facing(6.35), [(-20, 4), (34, 10), (22, 36), (6, 52), (-30, 44)], 0.05, 0.02)
    k.slab("Shaft amber", facing(6.5), [(478, 6), (536, -12), (560, 44), (512, 58)], 0.05, 0.02)

    k.group = "Starboard shaft"
    shaft = [(520, -60), (820, -60), (820, 250), (652, 250), (612, 130), (584, 82), (538, 4)]
    k.slab("Drum charcoal", facing(6.15), shaft, 0.2, 0.03)
    for quad in (
        [(560, -20), (596, -20), (612, 32), (586, 40)],
        [(586, 46), (600, 40), (628, 98), (606, 108)],
        [(616, -20), (700, -20), (716, 30), (640, 34)],
        [(640, 100), (720, 96), (728, 160), (652, 164)],
        [(650, 40), (724, 36), (730, 90), (662, 92)],
    ):
        k.slab("Ash dark", facing(6.05), quad, 0.1, 0.03)
    k.slab("Void", facing(6.0), [(628, 106), (644, 102), (652, 156), (638, 160)], 0.05, 0.01)
    for path, r in (
        (
            [
                (530, 14),
                (533, 34),
                (538, 60),
                (547, 86),
                (560, 106),
                (574, 119),
                (590, 126),
                (598, 140),
                (607, 170),
                (614, 198),
            ],
            0.062,
        ),
        (
            [
                (543, 14),
                (549, 36),
                (555, 62),
                (563, 84),
                (576, 106),
                (590, 118),
                (600, 128),
                (611, 144),
                (620, 172),
                (628, 200),
            ],
            0.05,
        ),
        (
            [
                (552, 18),
                (558, 38),
                (564, 62),
                (574, 86),
                (588, 108),
                (602, 118),
                (614, 130),
                (626, 152),
                (638, 184),
                (648, 214),
            ],
            0.062,
        ),
        ([(625, -14), (629, 14), (637, 40), (650, 70), (668, 100), (690, 132)], 0.07),
        ([(640, -14), (646, 14), (655, 40), (668, 66), (688, 96), (712, 124)], 0.06),
    ):
        line = curve(path, 11)
        k.tube("Hose steel", [point(u, v, 5.65) for u, v in line], r, 16, 0.22)
        k.tube(
            "Hull light", [point(*path[0], 5.65), point(path[0][0] + 0.8, path[0][1] + 5, 5.65)], r * 1.2, 18
        )
    k.tube(
        "Shaft",
        [point(u, v, 5.55) for u, v in curve([(551, 66), (556, 88), (566, 104), (578, 117)], 8)],
        0.024,
        10,
    )
    for path in (
        [(586, 98), (590, 104), (592, 110)],
        [(596, 111), (596, 101), (600, 97), (604, 103), (605, 112)],
    ):
        k.tube("Hull light", [point(u, v, 5.5) for u, v in curve(path, 6)], 0.02, 10)
    k.group = "Canister"
    x, y, z = point(562.6, 6, 5.5)
    k.lathe(
        "Canister", (x, y, z), "z", [(-0.2, 0.066), (-0.17, 0.088), (0.0, 0.1), (0.3, 0.1)], 32, 0.004, False
    )
    k.lathe("Glass", (x, y, z), "z", [(-0.23, 0.05), (-0.19, 0.075)], 32, 0, False)
    k.group = "Shaft lamps"
    for u, v, d, w, lean in LAMPS:
        plane = facing(d)
        quad = [
            (u - w, v - lean - 2),
            (u + w, v + lean - 2),
            (u + w, v + lean + 2.6),
            (u - w, v - lean + 2.6),
        ]
        k.slab("Charred", plane, patch(quad, -0.18, -0.7, 1.18, 1.7), 0.16, 0.02, 0.0)
        k.slab("Shaft lamp", plane, quad, 0.03, 0.01, 0.03)
        for i in range(1, 7):
            k.slab("Shaft", plane, patch(quad, i / 7 - 0.02, 0, i / 7 + 0.02, 1), 0.02, 0, 0.036)
        shade = [
            add(quad[3], (-1.5, 4)),
            add(quad[2], (1.5, 4)),
            add(quad[2], (1.5, 5.2)),
            add(quad[3], (-1.5, 5.2)),
        ]
        k.slab("Hull light", plane, shade, 0.1, 0.01, 0.08)


def hanging(k):
    """The instrument pod drops from the crown of the drum."""
    rng = Random(40)
    k.group = "Pod mast"
    for tone, sights in (
        ("Mast", ((252, -20, 5.7), (284, -20, 5.2), (283, 26, 5.2), (271, 36, 5.6))),
        ("Mast light", ((283, -20, 5.2), (308, -20, 5.0), (308, 21, 5.0), (285, 29, 5.2))),
        ("Mast light", ((308, -20, 5.0), (346, -20, 5.2), (332, 32, 5.2), (308, 21, 5.0))),
        ("Mast", ((345, -20, 5.2), (366, -20, 5.8), (343, 42, 5.7), (331, 32, 5.2))),
        ("Ash", ((284, 26, 5.18), (308, 20, 4.98), (307, 24, 5.03), (287, 31, 5.22))),
        ("Ash", ((308, 20, 4.98), (333, 28, 5.18), (330, 33, 5.22), (309, 24, 5.03))),
        (
            "Drum charcoal",
            ((280, 30, 5.3), (308, 24, 5.1), (332, 33, 5.3), (342, 54, 5.5), (300, 60, 5.4), (276, 48, 5.5)),
        ),
    ):
        face(k, tone, sights, 0.12, 0.01)
    k.slab("Hull white", facing(5.75), [(255, 0), (262, 0), (269, 30), (256, 32)], 0.1, 0.01)
    k.slab("Charred", facing(5.7), [(259, 8), (263, 8), (268, 26), (261, 25)], 0.05, 0.01)
    k.group = "Pod fairings"
    face(k, "Pod white", ((242, 70, 5.2), (268, 64, 5.1), (287, 103, 5.05), (264, 109.6, 5.15)), 0.06, 0.01)
    k.slab("Pod shade", facing(5.0), [(262, 95), (275, 90), (286, 103), (267, 108)], 0.02, 0.005)
    face(
        k,
        "Pod light",
        ((317, 58, 5.05), (334, 50, 5.15), (362, 48, 5.3), (340, 97, 5.1), (319, 97, 5.0)),
        0.3,
        0.02,
    )
    k.slab("Pod shade", facing(4.94), [(320, 88), (328, 84), (339, 92), (337, 98), (320, 98)], 0.03, 0.008)
    # A folded cowl curls around the starboard side.
    outer = [(361, 48), (367, 54), (371.6, 64), (372, 74), (368, 86), (360, 99), (351, 110.6)]
    inner = [(357, 58), (358, 63), (359, 70), (357, 78), (352, 88), (347, 97), (342, 101)]
    a = [point(u, v, 5.35) for u, v in outer]
    b = [point(u, v, 5.12) for u, v in inner]
    k.skin("Drum charcoal", a, b, (0.01, 0.05, 0), 0.008)
    k.tube("Hull light", a, 0.014, 10)
    k.slab("Pod light", facing(5.08), [(360, 56), (362, 60), (349, 97), (342, 100)], 0.05, 0.01)
    k.slab("Pod glint", facing(5.0), [(362, 84), (366, 82), (352, 110), (349, 107)], 0.05, 0.01)
    keel = [
        (266, 109),
        (286, 103),
        (314, 93),
        (342, 99),
        (350, 113),
        (336, 124),
        (318, 130),
        (298, 128),
        (282, 122),
    ]
    k.slab("Oil black", facing(5.15), keel, 0.5, 0.05)
    k.slab("Pod glint", facing(4.9), [(333, 111), (338.6, 113), (338, 116.4), (335, 116)], 0.05, 0.01)
    for a, b in (((288, 100), (291, 110)), ((308, 97), (306, 112)), ((310, 108), (312, 116))):
        rod(k, "Ash", [(*a, 4.95), (*b, 4.95)], 0.02)
    for path, r in (
        (
            [
                (308, 48, 4.75),
                (327, 48.6, 4.8),
                (338, 57, 4.85),
                (337, 68, 4.85),
                (325, 75.4, 4.8),
                (308, 75, 4.75),
            ],
            0.03,
        ),
        ([(327, 48.6, 4.8), (314, 64, 4.8), (314, 74, 4.8)], 0.022),
        ([(325, 75.4, 4.8), (331, 82, 4.8)], 0.022),
        ([(325, 75, 4.8), (336, 62, 4.85)], 0.018),
        ([(327, 83, 4.8), (319, 94, 4.8)], 0.018),
    ):
        rod(k, "Charred", path, r)
    for a, b in (((309, 48.2), (325, 48.6)), ((311, 75), (323, 75.4))):
        rod(k, "Chrome trim", [(*a, 4.72), (*b, 4.76)], 0.02)
    for u, v in ((327, 48.6), (325, 75.4)):
        k.ball("Chrome trim", point(u, v, 4.76), 0.034, 16)

    k.group = "Network monitor"
    board = through((261, 43, 4.7), (308, 33, 4.62), (276, 98, 4.58))
    shell = [(262, 41), (308, 32), (313, 91), (277, 98)]
    k.slab("Pod steel", board, shell, 0.4, 0.03)
    k.slab("Pod light", board, [(262, 40.6), (308, 31.6), (308.4, 35.4), (263, 44.6)], 0.42, 0.012, 0.02)
    glass = SCREENS["Network"]
    ring = [(269, 47), (304, 40), (309, 88), (281, 93)]
    k.frame("Pod light", board, patch(ring, -0.04, -0.03, 1.04, 1.03), ring, 0.04, 0.008, 0.03)
    k.slab("Pod shade", board, [(271.6, 48), (297, 42.6), (298, 48.6), (273, 54)], 0.02, 0.006, 0.02)
    for s, w, tone in ((0.06, 0.16, "Void"), (0.3, 0.4, "Rust brown"), (0.8, 0.12, "Void")):
        quad = [(271.6, 48), (297, 42.6), (298, 48.6), (273, 54)]
        k.slab(tone, board, patch(quad, s, 0.2, s + w, 0.8), 0.02, 0.003, 0.028)
    k.slab("Pod light", board, [(270, 56), (302, 50.4), (303, 55), (272, 60)], 0.04, 0.012, 0.045)
    k.frame("Charred", board, patch(glass, -0.1, -0.07, 1.1, 1.08), glass, 0.03, 0.005, 0.05)
    k.slab("Screen", board, glass, 0.012, 0, 0.022)
    k.slab("Void", board, [(304, 89), (309, 86.6), (309, 88), (305, 90.4)], 0.01, 0, 0.034)
    for _ in range(5):
        u, v = rng.uniform(264, 268), rng.uniform(52, 88)
        k.ball("Ash", board.at(u + (v - 50) * 0.24, v, 0.012), 0.01, 8)


def hoop(k, tone, center, radius, tilt, turn, thick, count=72):
    """A thin circle in space. Tilt leans it back, and turn spins it about the vertical."""
    path = []
    for i in range(count + 1):
        a = tau * i / count
        x, y, z = radius * cos(a), radius * sin(a) * sin(tilt), radius * sin(a) * cos(tilt)
        path.append(add(center, (x * cos(turn) - y * sin(turn), x * sin(turn) + y * cos(turn), z)))
    k.tube(tone, path, thick, 6)


def chart(k):
    """Projected worlds turn inside a cyan sphere above the terminals."""
    k.group = "Galactic chart"
    r = 58.5 * GLOBE[1] / 464
    k.ball("Cyan veil", GLOBE, r * 0.995, 64)
    for tilt, turn, thick, tone in (
        (0, 0, 0.0085, "Cyan rim"),
        (0, 1.12, 0.006, "Cyan thread"),
        (0, -0.98, 0.006, "Cyan thread"),
        (1.32, 0.0, 0.0055, "Cyan thread"),
        (1.2, 0.5, 0.0055, "Cyan thread"),
    ):
        hoop(k, tone, GLOBE, r, tilt, turn, thick)
    for t in (-0.6, 0.62):
        # Parallels sit above and below the equator.
        hoop(k, "Cyan thread", add(GLOBE, (0, 0, r * t)), r * (1 - t * t) ** 0.5, 1.571, 0, 0.0055)
    for u, v, size in (
        (204, 169, 7),
        (220, 166, 11),
        (241.6, 172.4, 13),
        (255, 187, 15),
        (245.4, 211.6, 18.4),
        (201, 211, 5.6),
        (208, 221.6, 9.8),
        (221.4, 229.6, 9.2),
        (232, 230.6, 5.8),
    ):
        center = point(u, v, GLOBE[1] - 0.1)
        s = size * center[1] / 464
        hoop(k, "Cyan line", center, s, 0, 0, 0.0042, 48)
        for turn in (1.25, -0.9):
            hoop(k, "Cyan line", center, s, 0, turn, 0.003, 48)
        for t in (-0.5, 0, 0.5):
            hoop(k, "Cyan line", add(center, (0, 0, s * t)), s * (1 - t * t) ** 0.5, 1.36, 0, 0.003, 48)
    # One world has a tilted ring.
    center = point(255, 187, GLOBE[1] - 0.1)
    path = []
    for i in range(49):
        a = tau * i / 48
        p, q = 21 * cos(a), 5.4 * sin(a)
        path.append(add(center, (0.0123 * (p * 0.84 - q * 0.55), 0.004 * q, -0.0123 * (p * 0.55 + q * 0.84))))
    k.tube("Cyan line", path, 0.0036, 6)


def core(k):
    """The dark drum that carries the terminals, with a projector on top."""
    k.group = "Terminal core"
    x, y = AXIS
    k.lathe("Drum charcoal", (x, y, 0), "z", [(0.0, 1.05), (1.5, 0.9), (1.86, 0.62)], 64, 0, False)
    k.lathe("Pod grey", (x, y, 0), "z", [(1.84, 0.46), (1.92, 0.42), (1.94, 0.3)], 48, 0.01, False)
    k.lathe("Cyan thread", (x, y, 0), "z", [(1.94, 0.26), (1.95, 0.25)], 48, 0, False)
    k.group = "Projector vanes"
    face(k, "Pod white", ((239, 285, 5.0), (262, 281.6, 5.2), (268, 283, 5.1), (264, 289, 4.95)), 0.03, 0.006)


def terminal(k, name, plane, quad, mouth, glass, cap, rows=None):
    """One leaning cabinet: a folded shell around a deep display bay."""
    k.group = name
    k.frame("Terminal", plane, quad, mouth, 0.12, 0.016, 0.02)
    k.slab("Drum charcoal", plane, patch(quad, -0.06, 0.0, 1.06, 1.0), 0.3, 0.02, -0.34)
    rear = plane.shifted(-0.17)
    front = [plane.at(u, v, -0.06) for u, v in mouth]
    back = [rear.at(u, v, -0.02) for u, v in patch(mouth, -0.02, -0.02, 1.02, 1.02)]
    ring = [[a, b, add(b, plane.normal, -0.02), add(a, plane.normal, -0.02)] for a, b in zip(front, back)]
    k.loft("Bay grey", ring, 0, True)
    k.slab("Oil black", rear, patch(mouth, -0.15, -0.1, 1.15, 1.1), 0.02, 0, -0.03)
    if glass:
        k.frame("Pod grey", rear, patch(glass, -0.05, -0.03, 1.05, 1.03), glass, 0.03, 0.006, 0.02)
        k.slab("Screen", rear, glass, 0.012, 0, 0.004)
    if cap:
        top = [plane.at(u, v, 0.03) for u, v in cap]
        k.skin("Terminal cap", top, [add(p, (0, 0.07, 0.004)) for p in top], (0, 0, -0.03), 0.01)


def radiator(k, plane, mouth, tubes, straps):
    """Frosted coolant drums glow behind two steel straps."""
    rear = plane.shifted(-0.16)
    k.slab("Teal dark", rear, patch(mouth, -0.03, -0.03, 1.03, 1.03), 0.02, 0, -0.04)
    front = [plane.at(u, v, 0.0) for u, v in mouth]
    back = [rear.at(u, v, -0.03) for u, v in mouth]
    ring = [[a, b, add(b, plane.normal, -0.02), add(a, plane.normal, -0.02)] for a, b in zip(front, back)]
    k.loft("Teal steel", ring, 0, True)
    for a, b, r in tubes:
        p, q = rear.at(*a, 0.05), rear.at(*b, 0.05)
        k.tube("Coolant", [blend(p, q, t) for t in (0, 0.03, 0.97, 1)], [r * 0.7, r, r, r * 0.7], 24)
        k.tube("Charred", [blend(p, q, -0.04), blend(p, q, 0.05)], r * 1.08, 24)
        k.tube("Charred", [blend(p, q, 0.95), blend(p, q, 1.04)], r * 1.08, 24)
    for strap in straps:
        k.slab("Hull", plane, strap, 0.03, 0.006, -0.01)


def lower_skirt(k, plane, band, foot, seams=()):
    """A black shadow gap over the kick plate."""
    k.slab("Void", plane, band, 0.05, 0, -0.03)
    k.slab("Skirt", plane, foot, 0.2, 0.02, 0.03)
    for a, b in seams:
        k.slab("Void", plane, [a, add(a, (0.8, 0)), add(b, (0.8, 0)), b], 0.01, 0, 0.034)


def terminals(k):
    """Four visible stations around the ring."""
    rng = Random(9)
    west = [(98, 296), (122, 288), (95, 432), (62, 424)]
    terminal(k, "West terminal", WEST, west, [(93, 306), (109, 302), (96, 366), (80, 369)], None, None)
    k.slab("Terminal", WEST, [(98, 273), (126, 271.6), (121, 290), (98, 297), (94, 300)], 0.3, 0.02, 0.03)
    k.slab("Terminal cap", WEST, [(97, 272), (126, 270.4), (126, 273), (97, 274.6)], 0.4, 0.01, 0.05)
    k.slab("Side glass", WEST, [(94, 307), (108, 303), (96, 362), (82, 366)], 0.02, 0, -0.1)
    k.slab("Bronze", WEST, [(74, 384), (90, 386), (82, 416), (67, 412)], 0.03, 0.01, 0.045)
    for u, v in ((87.6, 388), (82, 411)):
        k.ball("Hull light", WEST.at(u, v, 0.05), 0.012, 10)
    k.slab("Hull light", WEST, [(78, 372), (94, 371), (93, 374), (77, 374.6)], 0.08, 0.008, 0.05)
    lower_skirt(
        k,
        WEST,
        [(60, 424), (94, 433), (90, 446), (58, 434)],
        [(56, 434), (90, 446), (86, 464), (62, 456), (52, 446)],
    )

    left, right = (
        [(134, 262), (208, 259), (200, 358), (111, 360)],
        [(111, 360), (200, 358), (192.6, 440), (92, 437)],
    )
    bay = [(143, 268), (195, 267), (189, 350), (128, 350)]
    terminal(
        k,
        "Trade terminal",
        TRADE,
        left,
        bay,
        SCREENS["Contracts"],
        [(126, 263), (138, 260), (172, 257.6), (212, 257), (218, 260)],
    )
    vent = [(124, 373), (177, 373), (173, 417), (116, 416)]
    k.frame("Terminal", TRADE, right, vent, 0.12, 0.012, 0.02)
    k.slab(
        "Terminal shade",
        TRADE,
        [(126, 264), (134.4, 262), (111.4, 360), (92.4, 437), (85, 436)],
        0.4,
        0.02,
        0.016,
    )
    k.slab("Terminal", TRADE, [(208.4, 259), (217.6, 260), (208.4, 439), (193, 440)], 0.4, 0.02, 0.016)
    radiator(
        k,
        TRADE,
        vent,
        (((131, 385), (174, 384), 0.066), ((127, 403.6), (172, 402.4), 0.066)),
        (
            [(133, 373), (139.4, 373), (132.6, 416.4), (125.4, 416.4)],
            [(162, 373), (169.4, 373), (165.4, 417), (158, 417)],
        ),
    )
    shelf = through((128, 349.6, 4.62), (188, 349.6, 4.6), (150, 338, 4.8))
    k.slab("Terminal shade", shelf, [(126, 351), (189, 351), (188, 337), (148, 337)], 0.03, 0.008)
    keyboard(
        k,
        rng,
        shelf,
        [(139, 339), (181, 339), (177, 346.6), (132, 347.4)],
        14,
        4,
        ("Bezel iron", "Bezel iron", "Ash dark"),
        "Charred",
        0.014,
    )
    k.ball("Pip orange", shelf.at(185.6, 341, 0.02), 0.013, 14)
    k.ball("Hull white", shelf.at(185, 344.6, 0.02), 0.017, 14)
    k.tube("Hull light", [TRADE.at(*p, -0.1) for p in ((148, 322), (147, 334), (150, 338))], 0.008, 8)
    lower_skirt(
        k,
        TRADE,
        [(86, 436), (92, 437), (192, 440), (209, 439), (209, 450), (192, 451), (90, 447), (84, 446)],
        [
            (84, 446.4),
            (92, 447.4),
            (150, 451),
            (192, 451.4),
            (208.6, 450),
            (208, 473),
            (190, 475),
            (140, 473),
            (92, 468),
            (82, 464),
        ],
        (((192, 452), (190.6, 474)), ((92, 447.6), (91, 468))),
    )

    high, low = (
        [(232, 290), (302, 294), (310.4, 380), (229.4, 381)],
        [(229.4, 381), (310.4, 380), (315.6, 428), (227, 436)],
    )
    bay = [(242, 302), (293, 304), (297.4, 374), (242, 374)]
    terminal(
        k,
        "Crew terminal",
        CREW,
        high,
        bay,
        SCREENS["Pilot"],
        [(220, 288.6), (226, 286.6), (262, 288), (300, 291), (305, 294.4)],
    )
    k.slab("Terminal", CREW, low, 0.12, 0.012, 0.02)
    k.slab("Terminal", CREW, [(219.6, 289), (231.4, 290), (226.4, 436), (213, 437)], 0.4, 0.02, 0.016)
    k.slab("Terminal shade", CREW, [(302.6, 294), (306, 296), (320, 428), (316.2, 428)], 0.4, 0.015, 0.012)
    shelf = through((242, 373.6, 4.62), (297, 373.6, 4.7), (250, 362, 4.8))
    k.slab("Terminal", shelf, [(241, 375), (298, 375), (292, 362), (242, 362)], 0.03, 0.008)
    keyboard(
        k,
        rng,
        shelf,
        [(243, 364.4), (276, 364.4), (283, 371.6), (247.6, 372.6)],
        14,
        4,
        ("Bezel iron", "Bezel iron", "Ash dark"),
        "Charred",
        0.014,
    )
    k.ball("Pip orange", shelf.at(286.4, 366.6, 0.02), 0.013, 14)
    k.ball("Hull white", shelf.at(288.6, 369, 0.02), 0.017, 14)
    k.tube(
        "Hull light",
        [CREW.at(*p, -0.12) for p in curve([(281, 306), (282, 340), (282, 358), (278, 361)], 5)],
        0.009,
        8,
    )
    plate = [
        (242, 387.6),
        (298, 386),
        (303, 391),
        (303.6, 411),
        (299, 417),
        (243, 421),
        (236, 415),
        (236, 394),
    ]
    k.slab("Void", CREW, shrink(plate, -0.9), 0.02, 0, 0.022)
    k.slab("Name plate", CREW, plate, 0.04, 0.01, 0.045)
    for u, v in ((243, 391.6), (297, 389.6), (298.6, 412), (242.6, 416)):
        k.ball("Polished", CREW.at(u, v, 0.05), 0.013, 12)
    k.slab(
        "Badge dark",
        CREW,
        [(246, 410), (252, 407), (260, 407.6), (259, 412), (252, 413.4), (247, 413)],
        0.006,
        0.002,
        0.048,
    )
    lower_skirt(
        k,
        CREW,
        [(212, 436), (227, 436), (320, 427.6), (320, 437), (227, 446.6), (211, 447.6)],
        [
            (211.6, 447.6),
            (227, 446.8),
            (280, 442),
            (320, 437),
            (320.6, 455.6),
            (280, 463),
            (227, 468.6),
            (211, 469),
        ],
        (((226.4, 447), (225.6, 468.6)),),
    )

    k.group = "Inner cheek"
    face(
        k,
        "Drum charcoal",
        (
            (238, 270, 5.3),
            (308, 266, 5.0),
            (318, 330, 4.95),
            (331, 456, 4.98),
            (320, 457, 4.98),
            (306, 294, 5.1),
        ),
        0.05,
    )
    face(
        k,
        "Pod shade",
        ((226, 268, 5.5), (276, 268, 5.35), (310, 265, 5.05), (312, 292, 5.0), (236, 288, 5.2)),
        0.05,
        0.01,
    )
    k.slab("Terminal cap", facing(5.02), [(276, 269.6), (308, 264), (308, 266), (276, 271.4)], 0.1, 0.006)
    high, low = (
        [(318.4, 270), (339, 281), (351, 358), (331.4, 360)],
        [(331.4, 360), (351, 358), (360.6, 414), (340, 426)],
    )
    terminal(k, "East terminal", EAST, high, [(323.6, 278), (338, 283), (348, 349), (333.6, 347)], None, None)
    vent = [(340, 369.4), (353.4, 367), (359.6, 399), (346, 404)]
    k.frame("Terminal", EAST, low, vent, 0.12, 0.01, 0.02)
    k.slab("Terminal", EAST, [(308, 266), (317.6, 268), (339, 426), (330, 428)], 0.3, 0.012, 0.012)
    cap = [EAST.at(u, v, 0.03) for u, v in ((307, 265), (314, 265), (326, 269.6), (336, 275), (341, 282))]
    k.skin("Terminal cap", cap, [add(p, (-0.2, 0.3, 0.03)) for p in cap], (0, 0, -0.03), 0.01)
    k.slab("Side glass", EAST, [(324.4, 279), (337.6, 284), (347, 345), (333, 343)], 0.02, 0, -0.1)
    radiator(
        k,
        EAST,
        vent,
        (((342.6, 377), (349, 375.6), 0.05), ((345.6, 392.6), (352, 391), 0.05)),
        ([(349.6, 368), (351.6, 367.4), (358, 400), (355.6, 401)],),
    )
    lower_skirt(
        k,
        EAST,
        [(330, 427), (340, 426), (362, 414), (362.6, 422), (340, 435), (330, 437)],
        [(330, 437), (339, 435.4), (352, 429), (365, 420), (365, 440), (353, 449), (340, 455), (330, 457.6)],
        (((338.6, 436), (338.6, 455)),),
    )


def deck(k):
    """Polished plates bridge a warm service trench."""
    k.group = "Deck"
    for outline in (
        [(-190, 372), (60, 368), (62, 395), (28, 386), (0, 388), (-190, 402)],
        [(60, 368), (362, 368), (363, 407), (62, 395)],
        [(362, 368), (800, 378), (800, 395), (640, 390.6), (487, 386), (430, 393), (363, 407)],
        [(-190, 456), (0, 427), (55, 418), (62, 395), (363, 407), (300, 560), (-190, 560)],
        [
            (363, 407),
            (430, 420),
            (470, 428),
            (560, 426),
            (640, 421),
            (800, 408),
            (800, 462),
            (640, 447.6),
            (560, 445),
            (497, 446),
            (484, 458),
            (440, 560),
            (300, 560),
        ],
    ):
        k.slab("Dispatch plate", FLOOR, outline, 0.1)
    for a, b in (
        ((365, 424), (470, 480)),
        ((372, 440), (330, 480)),
        ((0, 440), (52, 430)),
        ((-60, 470), (84, 462)),
        ((430, 393), (420, 370)),
        ((398, 432), (470, 428)),
        ((398, 433), (404, 456)),
        ((404, 456), (482, 460)),
    ):
        k.slab("Drum shade", FLOOR, [a, b, add(b, (0.5, 0.7)), add(a, (0.5, 0.7))], 0.006, 0, 0.002)
    x, y, _ = FLOOR.at(377, 469)
    k.ring("Hull", (x, y, 0.002), 0.13, 0.11, 0.006, count=40)
    k.drum("Dispatch plate dark", (x, y, 0.002), 0.08, 0.006, count=32)
    k.group = "Trench lips"
    for path in (
        [(-190, 402), (0, 388), (28, 386), (62, 395)],
        [(363, 407), (430, 393), (487, 386), (640, 390.6), (800, 395)],
        [(-190, 456), (0, 427), (55, 418)],
        [(363, 408), (430, 420), (470, 428), (560, 426), (640, 421), (800, 408)],
        [(440, 540), (484, 458), (497, 446), (560, 445), (640, 447.6), (800, 462)],
    ):
        k.tube("Deck lip", [FLOOR.at(u, v, 0.0) for u, v in path], 0.018, 10)
    k.group = "Trench"
    k.slab("Trench tan", facing(6.62), [(-190, 384), (70, 384), (70, 470), (-190, 470)], 0.1)
    k.slab("Trench tan", facing(6.6), [(350, 384), (800, 384), (800, 470), (350, 470)], 0.1)
    k.slab("Trench floor", FLOOR.shifted(-0.95), [(-300, 560), (900, 560), (900, 390), (-300, 390)], 0.1)
    k.slab("Oil black", facing(6.3), [(356, 400), (430, 390), (482, 385), (452, 404), (356, 440)], 0.05, 0.02)
    k.slab("Oil black", facing(6.3), [(8, 384), (64, 394), (62, 412), (36, 398)], 0.05, 0.02)
    for a, b in (
        ((36, 400), (60, 407)),
        ((60, 407), (52, 420)),
        ((422, 412), (434, 408)),
        ((446, 406), (478, 399)),
        ((457, 404), (457, 426)),
    ):
        k.tube("Trench teal", [point(*a, 6.2), point(*b, 6.2)], 0.012, 8)
    for quad in (
        [(422, 412), (434, 408.4), (433, 418), (428, 420)],
        [(447, 406.4), (457, 404), (457, 425), (450, 414)],
    ):
        k.slab("Trench tan", facing(6.22), quad, 0.02, 0.004)
    k.ball("Trench steel", point(444, 422, 5.9), 0.09, 20)
    wall = facing(6.45)
    k.slab("Trench steel", wall, [(499, 389.6), (508, 389.6), (508, 411), (499.6, 411)], 0.12, 0.02)
    k.slab("Trench steel", wall, [(510, 399), (533, 400), (533.6, 412.4), (510, 410.4)], 0.12, 0.02, 0.06)
    k.frame(
        "Trench tan",
        wall,
        [(512, 401.4), (530, 402.2), (530, 409.4), (512, 408.4)],
        [(514, 403), (528, 403.6), (528, 408), (514, 407)],
        0.02,
        0.004,
        0.07,
    )
    x, y, z = wall.at(526, 393, 0.03)
    k.ring("Trench steel", (x, y, z), 0.066, 0.035, 0.06, "y", 0.006, 32)
    x, y, z = wall.at(511.6, 412, 0.02)
    k.ring("Trench steel", (x, y, z), 0.1, 0.07, 0.03, "y", 0.004, 32)
    k.slab("Trench steel", wall, [(524, 412), (529.6, 412), (531, 430), (525, 430)], 0.05, 0.01, 0.02)
    for a, b, r in (
        ((534, 403.4), (800, 416), 0.026),
        ((534, 410.6), (800, 426), 0.026),
        ((560, 396), (800, 402), 0.014),
    ):
        k.tube("Trench steel", [wall.at(*a, 0.06), wall.at(*b, 0.06)], r, 12)
    for u in (590, 646, 706):
        k.slab("Trench steel", wall, [(u, 399), (u + 5, 399), (u + 5, 424), (u, 424)], 0.05, 0.01, 0.04)
    for u, w in ((14, 7), (-60, 9), (-120, 9)):
        k.slab(
            "Trench steel", facing(6.5), [(u, 386), (u + w, 386), (u + w - 1, 440), (u - 1, 440)], 0.1, 0.02
        )
    k.group = "Near trench"
    k.slab("Trench tan", facing(4.92), [(470, 444), (800, 444), (800, 560), (470, 560)], 0.1)
    k.slab(
        "Oil black",
        facing(4.86),
        [(470, 444), (560, 445), (562, 456), (540, 456), (530, 540), (440, 540)],
        0.05,
        0.02,
    )
    face(k, "Trench steel", ((540, 456, 4.5), (578, 457, 4.5), (585, 463, 4.2), (548, 462, 4.2)), 0.03, 0.01)
    face(k, "Trench box", ((548, 462, 4.2), (585, 463, 4.2), (587, 520, 4.2), (549, 520, 4.2)), 0.4, 0.02)
    k.slab("Trench steel", facing(4.18), [(552, 471), (581, 472), (581, 473.4), (552, 472.4)], 0.01, 0.002)
    k.ball("Trench steel", point(578, 467, 4.17), 0.014, 12)
    for v, r in ((458, 0.05), (467, 0.034), (478, 0.05)):
        k.tube("Trench steel", [point(586, v, 4.7), point(800, v + 6, 4.7)], r, 14)
    path = curve([(503, 456), (506, 466), (509, 480), (510, 500)], 14)
    k.tube("Trench steel", [point(u, v, 4.6) for u, v in path], 0.06, 14, 0.25)
    for quad in ([(0, 436), (44, 429), (44, 442), (38, 446), (0, 449)],):
        k.slab("Dispatch plate dark", FLOOR, quad, 0.006, 0, 0.002)
    rivets(k, "Hull light", facing(6.58), (560, 392), (790, 397), 9, 0.012, 0.01)
    bead(k, "Trench steel", facing(4.9), [(566, 450), (800, 456)], 1.4, 0.03)


def dispatch():
    kit = Set()
    for part in (upper, lower, hoses, hanging, chart, core, terminals, deck):
        part(kit)
    heavens(kit, 205, (-150, 30, 800, 150), 1500)
    return kit

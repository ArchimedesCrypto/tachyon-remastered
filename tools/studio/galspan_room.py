"""GalSpan starbase control room. An original round set for a fixed camera.

The dark drum keeps the layout that players know: a stepped ceiling with its
downlights, tall ports, the numbered lift pod under a ribbed chute, a folding
instrument crane and a horseshoe desk around a sunken deck. Every part is
modeled here, and no retail artwork is used.
"""

from math import cos, pi, sin, tau
from random import Random

from .concourse import cabinet
from .sightline import (
    FLOOR,
    Barrel,
    Plane,
    Set,
    add,
    blend,
    curve,
    facing,
    patch,
    point,
    shrink,
    through,
)

# Corners of the live glass, clockwise from the top left, in the 640 by 480
# station layout. Each display stays dark until the game draws on it.
SCREENS = {
    "Map": ((411, 34), (444, 27), (450, 72), (413, 79)),
    "Pilot": ((61, 303), (105, 302), (105, 346), (59, 346)),
    "News": ((146, 258), (169, 258), (168, 283), (145, 283)),
    "Traffic": ((456, 299), (506, 301), (503, 343), (453, 341)),
    "Contracts": ((446, 371), (498, 382), (485, 418), (433, 407)),
}

# One vertical axis runs through the ceiling, the ports and the walkway.
AXIS = (0.3, 7.8)
WALL = Barrel(AXIS, 6.6)
START, END = -0.42, pi + 0.42
WELL = (0.67, 4.82)

POD = facing(11.1)
DOOR = through((235, 222, 11.0), (200, 222, 11.0), (235, 312, 10.85))
CHUTE = through((205, 170, 11.6), (270, 170, 11.6), (250, 0, 10.2))
VANE = through((560, 0, 9.6), (640, 0, 8.7), (560, 250, 9.6))
BOOTH = facing(5.25)
STAND = facing(8.7)
MAST = facing(7.1)
CRANE = through((475, 79, 6.0), (475, 153, 8.4), (592, 95, 6.9))
DESK = through((302, 332, 6.05), (424, 338, 5.7), (302, 376, 5.98))
WING = through((530, 352, 4.95), (640, 384, 4.0), (520, 408, 4.8))
TOWER = through((440, 285, 5.25), (520, 288, 5.05), (405, 415, 4.62))
HATCH = through((440, 358, 4.88), (505, 362, 4.8), (424, 408, 4.5))

SIGNS = (("01", 236.5, 189.5, POD.at(236, 189, 0.15)[1], 0.46),)


def rounded(quad, amount=0.12, steps=3):
    """Soften the corners of a traced opening."""
    result = []
    for i, p in enumerate(quad):
        a, b = blend(p, quad[i - 1], amount), blend(p, quad[(i + 1) % len(quad)], amount)
        for j in range(steps + 1):
            t = j / steps
            result.append(blend(blend(a, p, t), blend(p, b, t), t))
    return result


def slats(k, plane, rows, height=4.6, lift=0.03):
    """Canted cooling fins in dark slots."""
    for a, b in rows:
        k.slab("Soot", plane, [a, b, add(b, (-1, height)), add(a, (-1, height))], 0.02, 0, 0.004)
        # The shaded face shows below a folded, lit lip with a pointed end.
        fin = [
            add(a, (1.2, height * 0.1)),
            add(b, (0.6, 0)),
            add(b, (-1.4, height * 0.78)),
            add(b, (-6, height * 0.42)),
            add(a, (0, height * 0.6)),
        ]
        k.slab("Louvre", plane, fin, 0.05, 0.008, lift)


def ceiling(k):
    """Bright coves step up from a black soffit over the ports."""
    k.group = "Ceiling coves"
    for finish, (r0, z0), (r1, z1) in (
        ("Soffit", (5.55, 5.46), (6.48, 6.8)),
        ("Chrome trim", (6.44, 6.8), (6.47, 7.14)),
        ("Soot", (6.62, 7.12), (6.9, 7.62)),
        ("Hull", (6.86, 7.62), (6.98, 8.0)),
        ("Ash dark", (7.16, 8.0), (7.42, 8.62)),
        ("Ash", (7.36, 8.62), (7.5, 9.1)),
        ("Ash dark", (7.7, 9.1), (8.0, 9.9)),
        ("Ash", (7.9, 9.9), (8.2, 10.8)),
        ("Ash dark", (8.3, 10.8), (8.6, 13)),
    ):
        section = [(r0, z0), (r1, z1), (r1 + 0.5, z1), (r0 + 0.5, z0)]
        k.arc(finish, AXIS, section, START, END, 96, 0.012)
    k.arc("Soot", AXIS, [(5.62, 5.4), (5.56, 5.47), (7.0, 5.6), (7.0, 5.36)], START, END, 96)
    k.arc("Charred", AXIS, [(5.5, 5.44), (5.5, 5.56), (5.6, 5.62), (5.6, 5.42)], START, END, 96, 0.012)
    k.group = "Downlights"
    for u, v, d, r in (
        (5, 24, 8.3, 0.2),
        (128, 62.5, 10.9, 0.27),
        (317, 90, 13.2, 0.23),
        (404, 89, 13.0, 0.23),
        (507, 78, 11.8, 0.25),
        (4, -7, 7.4, 0.3),
        (706, 14, 8.2, 0.2),
        (-74, -20, 6.6, 0.2),
    ):
        x, y, z = point(u, v, d)
        k.ring("Ash light", (x, y, z + 0.02), r * 1.3, r * 1.02, 0.05, bevel=0.008, count=48)
        k.drum("Tube", (x, y, z + 0.02), r, 0.03, count=48)


def drum(k):
    """The port wall is one cylinder with four rounded openings."""
    k.group = "Port wall"
    spans = [
        (WALL.azimuth(b), WALL.azimuth(a)) for a, b in ((-160, -40), (22, 137.5), (281, 388), (420, 541.5))
    ]
    sill, head = 0.75, 4.75
    k.arc("Ash dark", AXIS, [(6.6, 0), (6.6, sill), (6.9, sill), (6.9, 0)], START, END, 96)
    k.arc(
        "Ash", AXIS, [(6.55, sill - 0.1), (6.5, sill), (6.9, sill), (6.9, sill - 0.1)], START, END, 96, 0.012
    )
    k.arc("Soot", AXIS, [(6.6, head), (6.6, 5.5), (6.9, 5.5), (6.9, head)], START, END, 96)
    lip = [(6.42, head + 0.24), (6.42, head + 0.3), (6.6, head + 0.3), (6.6, head + 0.24)]
    k.arc("Ash", AXIS, lip, START, END, 96)
    edge = END
    for low, high in [*sorted(spans, reverse=True), (START, START)]:
        k.arc("Hull", AXIS, [(6.6, sill), (6.6, head), (6.9, head), (6.9, sill)], high, edge, 24)
        edge = low
    for a0, a1 in spans:
        # A thin black gasket and quarter-round corners outline the glazing.
        for a, turn in ((a0, 1), (a1, -1)):
            jamb = [(6.5, sill), (6.5, head), (6.9, head), (6.9, sill)]
            k.arc("Charred", AXIS, jamb, a - 0.007, a + 0.007, 1)
            for z, side, r in ((head, -1, 0.42), (sill, 1, 0.2)):
                arch = [(0, 0)]
                arch += [(r * (1 - sin(pi * i / 16)), r * (1 - cos(pi * i / 16))) for i in range(9)]
                k.loft(
                    "Charred",
                    [
                        [WALL.spot(a + turn * s / 6.6, z + side * t, lift) for s, t in arch]
                        for lift in (0.05, -0.25)
                    ],
                )
        k.arc("Charred", AXIS, [(6.5, head - 0.06), (6.5, head), (6.9, head), (6.9, head - 0.06)], a0, a1, 24)
    for u in (326, 338.5, 351, 452, 464, 476, 502, 516):
        # Dark ribs under the rear sills.
        k.wrap("Charred", WALL, [(u, 266), (u + 6, 266)], [(u + 2, 280), (u + 4, 280)], 0.1, 0.01, 0.07)
    k.group = "Port services"
    x, y, z = WALL.at(167, 130, 0.12)
    face = facing(y)
    for r, d, tone in (
        (0.2, 0.1, "Ash light"),
        (0.15, 0.13, "Charred"),
        (0.115, 0.16, "Ash light"),
        (0.075, 0.18, "Charred"),
    ):
        k.drum(tone, (x, y - d / 2, z), r, d, "y", 0.01, 40)
    bracket = [(174, 128), (182, 130), (185, 141), (188, 146), (174, 145), (172, 139)]
    k.slab("Charred", face, bracket, 0.2, 0.02)
    cable = curve([(159, 133), (151, 134), (149, 139), (149, 150)], 4)
    k.tube("Charred", [face.at(u, v, 0.05) for u, v in cable], 0.035)
    k.slab("Ash dark", face, [(147, 149), (156, 149), (156.5, 166), (147, 166)], 0.2, 0.03, 0.05)
    k.slab("Hull", face, [(148.5, 151), (154.5, 151), (155, 164), (148.5, 164)], 0.05, 0.02, 0.09)
    pier = facing(12.6)
    k.slab("Hull", pier, [(544, 100), (560, 100), (560, 262), (543, 262)], 0.3, 0.04)
    k.slab("Hull light", pier, [(545, 158), (556, 158), (556, 246), (545, 246)], 0.06, 0.03, 0.05)
    k.slab("Pit plate", pier, [(548, 140), (557, 140), (556, 164), (549, 164)], 0.14, 0.03, 0.16)
    k.slab("Hull light", pier, [(551, 164), (559, 164), (559, 172), (551, 172)], 0.1, 0.03, 0.12)


def columns(k):
    """Plated service shafts run from deck to ceiling."""
    k.group = "Service shafts"
    for u, d, r, low, joints in (
        (403.5, 14.1, 0.93, 0.12, (2.72, 4.05)),
        (-31, 8.1, 0.9, 0, (2.92, 4.7)),
        (694, 8.6, 0.9, 0, (2.92, 4.7)),
    ):
        x, y, _ = point(u, 200, d)
        k.lathe("Shaft", (x, y, 0), "z", [(low, r), (7.2, r)], 96, 0, False)
        k.lathe(
            "Ash", (x, y, 0), "z", [(low, r * 1.07), (low + 0.22, r * 1.07), (low + 0.3, r)], 96, 0, False
        )
        for z in joints:
            k.lathe("Soot", (x, y, 0), "z", [(z, r * 1.004), (z + 0.035, r * 1.004)], 96, 0, False)
        for a in (pi * 1.12, pi * 1.88):
            c, s = x + r * cos(a), y + r * sin(a)
            k.beam("Shaft", (c, s, low), (c, s, 7), 0.07, 0.07, 0.015)
    k.group = "Service lift"
    lift = facing(14.1 - 0.94)
    k.slab("Hull light", lift, [(388, 163), (419, 163), (419, 166), (388, 166)], 0.2, 0.02, 0.04)
    k.slab("Charred", lift, [(386, 241), (421, 241), (423, 288), (384, 288)], 0.4, 0.03, 0.05)
    k.slab("Copper plate", lift, [(391, 246), (416, 246), (418, 288), (389, 288)], 0.1, 0.01, 0.06)
    for u in (396, 403.5, 411):
        k.slab("Soot", lift, [(u, 247), (u + 0.8, 247), (u + 0.8, 288), (u, 288)], 0.02, 0, 0.066)
    k.slab("Hull light", lift, [(389, 288), (418, 288), (420, 290), (387, 290)], 0.1, 0.01, 0.12)
    k.slab("Ash dark", lift, [(396, 229.4), (412, 229.4), (413, 236), (395, 236)], 0.16, 0.02, 0.12)
    k.slab("Rose lamp", lift, [(398, 232), (410, 232), (410, 234), (398, 234)], 0.04, 0.006, 0.14)
    k.slab("Pip amber", lift, [(389.2, 272), (390.4, 272), (390.4, 275), (389.2, 275)], 0.02, 0, 0.08)
    k.group = "Port access frame"
    frame = through((-8, 60, 7.1), (18, 60, 7.5), (-8, 200, 7.1))
    outer = [(-20, 66), (6, 69), (16, 78), (8, 136), (-20, 126)]
    inner = [(-20, 72), (4, 73), (7, 79), (3, 128), (-20, 122)]
    k.frame("Bronze", frame, outer, inner, 0.1, 0.012, 0.04)


def chutes(k):
    k.group = "Lift chute"
    outline = [(202, 169), (272, 172), (276, 60), (283, -20), (235, -20), (222, 50)]
    k.slab("Chute", CHUTE, outline, 0.5, 0.02)
    side = [(235, -20), (237, -20), (207, 145), (202, 169), (199, 135), (216, 60)]
    k.slab("Hull light", CHUTE, side, 0.1, 0.01, 0.06)
    k.slab("Hull", CHUTE, [(231, -20), (234.4, -20), (201, 126), (198, 130)], 0.4, 0.02, -0.05)
    rows = [
        ((241, 13.5), (273, 19)),
        ((235, 35.5), (271, 41)),
        ((231, 55.5), (268, 61)),
        ((227, 74), (267, 79)),
        ((224, 91), (266, 96)),
        ((221, 107), (265, 112)),
        ((219, 122), (264, 127)),
        ((216, 137), (264, 141)),
        ((213, 150.5), (263, 154.5)),
        ((247, -7), (276, -2)),
    ]
    slats(k, CHUTE, rows, 6.4)
    k.slab("Soot", CHUTE, [(202, 161), (272, 164), (272, 176), (201, 171)], 0.05, 0.01, 0.03)
    k.slab("Charred", CHUTE, [(210, 164), (264, 167), (264, 170), (210, 167)], 0.05, 0.01, 0.05)
    k.slab("Hull", facing(11.9), [(197, 130), (203, 130), (203, 158), (197, 148)], 0.2, 0.04)
    k.group = "Starboard fins"
    outline = [(558, -20), (616, -20), (622, 20), (637, 82), (700, 120), (700, 262), (558, 262)]
    k.slab("Chute", VANE, outline, 0.4, 0.02)
    k.slab(
        "Ash", VANE, [(616, -20), (619, -20), (625, 20), (640, 82), (637, 82), (622, 20)], 0.3, 0.015, 0.08
    )
    rows = [
        ((u0, v), (u1, v - tilt))
        for v, u0, u1, tilt in (
            (6, 564, 609, 13),
            (27, 565, 612, 14),
            (44, 566, 616, 12),
            (61, 568, 620, 11),
            (77, 566, 623, 10),
            (94, 566, 630, 9),
            (110, 566, 670, 11),
            (125, 566, 690, 10),
            (138, 566, 690, 9),
            (151, 566, 690, 9),
            (164, 565, 690, 9),
            (177, 564, 690, 9),
            (190, 564, 690, 8),
            (203, 562, 690, 7),
            (215, 562, 690, 6),
            (227.5, 562, 690, 5),
            (240, 561, 690, 4),
            (252, 561, 690, 3),
        )
    ]
    slats(k, VANE, rows, 6.8)


def pod(k):
    """The numbered lift housing, its freight door and a pair of status bays."""
    k.group = "Lift housing"
    rear = facing(11.7)
    for path, foot in (
        ([(207, 141), (190, 147), (173, 163), (159, 186), (151, 212)], [(196, 216)]),
        ([(299, 216), (294, 200), (285, 186), (268, 174)], [(262, 216)]),
    ):
        # Pressed domes swell out behind the shoulders of the hood.
        dome = curve(path, 6)
        u, v = foot[0]
        shells = []
        for i in range(9):
            t = i / 8 * pi / 2
            shells.append([rear.at(*blend(p, (u, v), 1 - cos(t)), 0.55 * sin(t)) for p in [*dome, (u, v)]])
        k.loft("Hull", shells[:-1])
    hood = [(145, 213), (185, 204), (200, 177), (272, 180), (286, 207), (321, 217), (322, 303), (302, 303)]
    hood += [(284, 314), (200, 316), (176, 308), (137, 308)]
    k.slab("Pod grey", POD, hood, 0.9, 0.05)
    for path in (
        [(145, 212), (185, 203.4), (200.6, 176.4), (272, 179.4), (286, 206.4), (321, 216.4)],
        [(168, 296), (193, 215), (197, 212), (272, 212.6), (276, 216), (298, 294)],
    ):
        k.tube("Hull light", [POD.at(u, v, 0.05) for u, v in path], 0.045, 8)
    k.slab("Pod grey", POD, [(203, 181), (270, 183), (280, 208), (188, 208)], 0.08, 0.02, 0.06)
    k.slab(
        "Soot",
        POD,
        [(194, 214), (275, 214), (300, 296), (284, 315), (199, 317), (164, 296)],
        0.05,
        0.01,
        0.02,
    )
    door = [(195, 221), (274, 222), (297, 293), (283, 312), (200, 314.6), (167, 295)]
    k.slab("Door grey", DOOR, door, 0.1, 0.03, 0.02)
    k.slab("Soot", DOOR, [(192, 291.6), (278, 291.6), (278, 292.3), (192, 292.3)], 0.02, 0, 0.024)
    chevron = [(184, 266), (280, 266), (234, 301)]
    k.slab("Olive paint", DOOR, chevron, 0.004, 0, 0.023)
    k.stripes("Ochre faded", DOOR, chevron, 17, 0.45, (1, 0.72), 0.026)
    disc = [(234.5 + 9.5 * cos(tau * i / 40), 244.5 + 7.6 * sin(tau * i / 40)) for i in range(40)]
    k.slab("Badge", DOOR, disc, 0.03, 0.008, 0.045)
    for s in (-1, 1):
        # Two crescents hold the disc, open at the crown.
        horn = [
            (9, -5.6),
            (12.6, -6),
            (15, -1),
            (14.6, 4),
            (11, 8.4),
            (3.4, 10.4),
            (6.4, 8),
            (10.4, 4.4),
            (11.4, 0),
        ]
        k.slab("Badge dark", DOOR, [(234.5 + s * u, 245 + v) for u, v in horn], 0.03, 0.006, 0.04)
    k.slab("Hull light", POD, [(217, 202), (256, 202), (262, 210.6), (212, 210.6)], 0.05, 0.02, 0.16)
    k.slab("Tube dim", POD, [(220, 203.4), (253, 203.4), (257, 209), (217, 209)], 0.03, 0.01, 0.18)
    for u, s in ((176, 1), (293, -1)):
        k.slab("Pale stencil", POD, [(u - 3 * s, 228), (u + 4 * s, 231.4), (u - 3 * s, 235)], 0.004, 0, 0.006)
    k.group = "Lift status"
    bay = [(141, 239), (182, 239), (167, 289), (165, 300), (174, 306), (136, 306)]
    k.slab("Charred", POD, bay, 0.1, 0.01, 0.05)
    k.slab("Soot", POD, [(143, 242), (177, 242), (164, 297), (140, 303)], 0.03, 0, 0.055)
    cabinet(k, POD.shifted(0.14), SCREENS["News"], (0.13, 0.1), 0.12, "Ash light", "Ash", 0.05)
    for tone, lift, quad in (
        ("Ash", 0.09, [(144, 246), (165, 246), (165, 248), (144, 248)]),
        ("Ash", 0.1, [(166, 246), (178, 246), (177, 251), (166, 251)]),
        ("Glow teal", 0.1, [(167.4, 252), (169.4, 252), (169.4, 253.6), (167.4, 253.6)]),
        ("Sodium", 0.1, [(148, 290.2), (152, 290.2), (152, 293), (148, 293)]),
        ("Ash", 0.1, [(142, 295), (147, 295), (147, 305), (142, 305)]),
        ("Ash dark", 0.1, [(149, 294), (153, 294), (153, 300), (149, 300)]),
        ("Ash", 0.1, [(158, 293), (164, 293), (164, 304), (156, 304)]),
        ("Charred", 0.05, [(286, 243), (319, 243), (320, 300), (302, 300), (298, 291)]),
        ("Soot", 0.056, [(289, 246), (317, 246), (318, 297), (303, 297), (299, 289)]),
        ("Sodium", 0.1, [(295, 247.4), (298, 247.4), (298, 250), (295, 250)]),
        ("Glow teal", 0.1, [(293, 259), (295, 259), (296, 264), (294, 264)]),
        ("Ash", 0.1, [(296, 266), (299, 266), (299, 269), (296, 269)]),
        ("Ash dark", 0.1, [(305, 292), (316, 292), (316, 299), (305, 299)]),
    ):
        k.slab(tone, POD, quad, 0.05, 0.006, lift)
    slot = rounded([(301, 255), (312, 255), (316, 262), (316, 289), (303, 289), (301, 282)], 0.2)
    k.frame("Ash light", POD, slot, shrink(slot, 1.8), 0.08, 0.01, 0.12)
    k.tube("Ash", [POD.at(307.5, 262, 0.1), POD.at(306, 283, 0.1)], 0.06, 10)
    k.group = "Lift ramp"
    ramp = [(196, 313.6), (287, 312), (306, 317), (306, 357), (276, 359), (262, 357), (238, 344), (222, 332)]
    k.slab("Soot", FLOOR, ramp, 0.02, 0, 0.012)
    for i in range(16):
        # Canted treads catch the violet strip light at the sill.
        a, b = (199 + i * 6.6, 314), (252 + i * 6.6, 360)
        b = blend(a, b, min(1, (358 - max(0, 262 - b[0]) * 0.7 - 314) / 46))
        if b[0] > 306:
            b = blend(a, b, (306 - a[0]) / (b[0] - a[0]))
        k.beam("Tread steel", FLOOR.at(*a, 0.06), FLOOR.at(*b, 0.06), 0.085, 0.05, 0.01)
    k.slab("Violet tube", facing(10.6), [(285, 303), (288, 303), (302, 314), (298, 314)], 0.05, 0.01)
    k.slab("Ash light", facing(10.4), [(286, 302), (330, 302), (330, 316), (305, 316)], 0.4, 0.03, -0.1)


def walkway(k):
    """A dark polished deck with two wells cut into it."""
    k.group = "Walkway"
    edge = curve([(20, 477), (62, 469), (92, 456), (124, 434), (152, 415), (190, 389)], 6)
    port = [FLOOR.at(*p) for p in edge]
    x, y = WELL
    rim = [(x + 1.68 * cos(a), y + 1.68 * sin(a), 0) for a in (pi * (1.32 - i / 40) for i in range(33))]
    outline = [*rim, (3.6, 6.6, 0), (9, 6.6, 0), (9, 15, 0), (-9, 15, 0), (-9, 7.4, 0), (-2.6, 7.4, 0)]
    outline += [(-1.95, 6.95, 0), *reversed(port), (-9, 4.3, 0), (-9, 2.2, 0), (rim[0][0], 2.2, 0)]
    k.loft("Walkway", [outline, [(a, b, -0.12) for a, b, _ in outline]])
    # Fine inlaid joints and a hatch sit flush with the deck.
    for a, b, w in (
        ((196, 399), (274, 391), 1.3),
        ((183, 415), (199, 446), 0.5),
        ((270, 392), (283, 360), 0.4),
        ((180, 330), (181, 372), 0.4),
        ((196, 446), (228, 444), 0.4),
        ((141, 374), (181, 376), 0.4),
    ):
        k.slab("Ash", FLOOR, [a, b, add(b, (0.4, w)), add(a, (0.4, w))], 0.01, 0, 0.003)
    hatch = [(145, 332), (170, 332), (169, 361), (142, 361)]
    k.frame("Ash light", FLOOR, rounded(hatch), rounded(shrink(hatch, 0.6)), 0.01, 0, 0.003)
    k.drum("Ash", FLOOR.at(161, 452, 0.002), 0.09, 0.008, count=40)
    k.drum("Walkway dark", FLOOR.at(161, 452, 0.004), 0.075, 0.008, count=40)
    k.group = "Kiosk pit"
    pit = Plane((0, 0, -0.75), (0, 0, 1))
    k.slab("Soot", pit, [(-150, 540), (260, 540), (260, 378), (-150, 378)], 0.05)
    k.skin("Violet steel", port, [(a, b, -0.76) for a, b, _ in port], (0.01, 0.03, 0), 0.01)
    lip = [(a, b, 0.012) for a, b, _ in port]
    k.skin("Hull light", lip, [add(p, (0.03, -0.05, 0)) for p in lip], (0, 0, -0.02))
    for i in range(13):
        # Each slat stays below the deck at its own row of the frame.
        v = 410 + i * 5.6
        d = 1.06 * point(0, 206, 2.55 * 464 / (v - 206))[1]
        k.beam(
            "Tread steel" if i % 3 else "Ash dark", point(18, v, d), point(108, v + 1, d), 0.07, 0.03, 0.008
        )
    # A strip-lit step returns to the deck behind the booth.
    step = curve(
        [(132, 377.6), (160, 377), (180, 379.4), (190.6, 385), (189, 390), (170, 402), (146, 417)], 5
    )
    k.slab("Violet light", facing(6.42), [*step, (132, 410)], 0.05)
    step = curve([(132, 379.4), (160, 378.8), (179, 381), (188, 386), (187, 390), (168, 402), (146, 417)], 5)
    k.slab("Navy panel", facing(6.4), [*step, (132, 410)], 0.05)
    k.slab("Violet tube", facing(6.32), [(136, 383.6), (158, 384.4), (158, 391.6), (136, 390.6)], 0.05, 0.012)
    for i in range(4):
        v, u = 399 + 3.6 * i, 172 - 5 * i
        k.slab("Soot", facing(6.36), [(146, v), (u, v), (u - 1, v + 1.4), (146, v + 1.4)], 0.02)
    k.tube("Ash", [point(u, v, 5.5) for u, v in ((137, 403), (150, 417))], 0.035, 12)


def well(k):
    """Concentric deck rings and a lit curb surround the operator."""
    k.group = "Operations well"
    k.arc("Walkway dark", WELL, [(0.02, -0.34), (0.02, -0.3), (2.4, -0.3), (2.4, -0.34)], 0, tau, 96)
    for i in range(11):
        r = 0.2 + 0.135 * i
        k.arc("Soot", WELL, [(r, -0.3), (r, -0.298), (r + 0.006, -0.298), (r + 0.006, -0.3)], 0, tau, 96)
        if i % 3 == 1:
            band = [(r + 0.03, -0.3), (r + 0.03, -0.297), (r + 0.11, -0.297), (r + 0.11, -0.3)]
            k.arc("Walkway", WELL, band, 0, tau, 96)
    for tone, bevel, section in (
        ("Violet steel", 0, [(1.52, -0.32), (1.6, -0.03), (1.75, -0.03), (1.75, -0.32)]),
        ("Hull light", 0.012, [(1.59, -0.05), (1.59, 0.03), (1.71, 0.03), (1.71, -0.05)]),
        ("Violet steel", 0.01, [(1.3, -0.3), (1.34, -0.26), (1.54, -0.26), (1.56, -0.3)]),
    ):
        k.arc(tone, WELL, section, 1.1, 4.4, 72, bevel)
    for a0, a1 in ((2.12, 2.34), (2.62, 2.92), (3.3, 3.6)):
        k.arc("Violet tube", WELL, [(1.545, -0.17), (1.565, -0.1), (1.585, -0.1), (1.565, -0.17)], a0, a1, 12)


def gauges(k, rng, plane, quad, tones, dense=1.0):
    """Status lights behind a deep rounded hood, over a bright sill."""
    outer = rounded(patch(quad, -0.12, -0.1, 1.12, 1.12), 0.2)
    k.frame("Ash", plane, outer, rounded(quad, 0.2), 0.09, 0.008, 0.07)
    rear = plane.shifted(0.004)
    k.slab("Soot", rear, patch(quad, -0.08, -0.08, 1.08, 1.08), 0.02)
    k.slab("Hull light", rear, patch(quad, 0.02, 0.87, 0.98, 1.04), 0.05, 0.012, 0.05)
    for s, w in ((0.32, 0.11), (0.55, 0.07)):
        k.slab("Ash", rear, patch(quad, s, 0.2, s + w, 0.8), 0.03, 0.012, 0.012)
    for i in range(12):
        for j in range(15):
            if rng.random() > 0.2 * dense:
                continue
            s, t = 0.05 + i * 0.077, 0.05 + j * 0.053
            w = rng.choice((0.045, 0.045, 0.1))
            k.slab(rng.choice(tones), rear, patch(quad, s, t, s + w, t + 0.024), 0.01, 0, 0.025)


def keys(k, plane, quad, count, lift=0.03):
    k.slab("Soot", plane, patch(quad, -0.03, -0.12, 1.05, 1.18), 0.03, 0.006, lift * 0.4)
    for i in range(count):
        cap = patch(quad, (i + 0.06) / count, 0.04, (i + 0.9) / count, 0.92)
        k.slab("Key white", plane, cap, 0.03, 0.006, lift)


def desk(k):
    """A horseshoe console wraps around the well."""
    rng = Random(31)
    green, amber = ("Pip lime", "Pip lime", "Pip green"), ("Pip gold", "Pip gold", "Pip amber")
    k.group = "Port desk"
    k.slab("Bezel olive", DESK, [(302, 331), (426, 336), (416, 386), (302, 375)], 0.3, 0.02)
    rim = [(426, 334.6), (302, 330), (302, 375), (416, 385.6)]
    k.tube("Hull light", [DESK.at(u, v, 0.03) for u, v in rim], 0.018, 8)
    for quad, tones in (
        ([(328, 342), (347, 342), (347, 367), (326, 367)], green),
        ([(361, 342), (381, 342), (381, 369.4), (359, 368.6)], amber),
        ([(395, 344), (415, 345), (412, 373), (391, 371.4)], amber),
    ):
        gauges(k, rng, DESK, quad, tones)
    top = [(302, 318), (330, 316), (372, 314), (431, 314)]
    low = [(300, 326), (330, 325.4), (372, 326), (430, 328)]

    def brow(plane, low, rear, lift, drop):
        front = [plane.at(u, v, lift) for u, v in low]
        k.skin("Hull white", rear, front, (0, 0, -0.06), 0.02)
        k.skin("Charred", front, [plane.at(u, v + drop, lift - 0.05) for u, v in low], (0, 0.12, 0), 0.008)
        a = [plane.at(u, v + drop * 0.3, lift + 0.02) for u, v in low]
        b = [plane.at(u, v + drop * 0.62, lift + 0.02) for u, v in low]
        k.skin("Hull light", a, b, (0, 0.04, 0), 0.005)

    brow(DESK, low, [point(u, v, 6.5) for u, v in top], 0.12, 4.6)
    k.slab("Hull light", DESK, [(301, 319), (306, 319), (306, 378), (299, 372)], 0.4, 0.03, 0.06)
    shelf = through((302, 377, 5.95), (412, 387, 5.6), (300, 389, 5.55))
    k.slab("Hull light", shelf, [(301, 376), (416, 386), (409, 398), (296, 385)], 0.05, 0.015)
    keys(k, shelf, [(379, 384), (407, 389.6), (403, 394.8), (375, 389)], 4)
    for i in range(12):
        u = 324.5 + i * 2
        k.slab("Ash", shelf, [(u, 381), (u + 1.2, 381.1), (u + 1.2, 383.4), (u, 383.2)], 0.01, 0, 0.006)
    lip = through((296, 386, 5.56), (408, 399, 5.2), (296, 394, 5.6))
    nose = [(296, 385), (409, 398), (407, 409), (330, 396), (288, 391), (289, 384)]
    k.slab("Violet steel", lip, nose, 0.08, 0.02)
    skirt = through((296, 392, 5.85), (430, 402, 5.7), (296, 430, 5.85))
    k.slab("Navy panel", skirt, [(296, 388), (440, 400), (440, 438), (296, 432)], 0.1)
    for u in (303, 330, 344.6, 365, 384, 402, 420):
        v = 392 + (u - 300) * 0.07
        k.slab("Violet steel", skirt, [(u, v), (u + 1.6, v), (u + 1.6, 427), (u, 427)], 0.05, 0.008, 0.03)
    k.tube("Violet steel", [skirt.at(298, 386, 0.12), skirt.at(298, 434, 0.12)], 0.045, 16)

    k.group = "Starboard desk"
    face = [(531, 353), (541, 351), (800, 428), (800, 518), (519, 411)]
    k.slab("Bezel olive", WING, face, 0.3, 0.02)
    rim = [(800, 516), (519.6, 410.6), (532, 356), (541, 351.6), (800, 428.4)]
    k.tube("Hull light", [WING.at(u, v, 0.03) for u, v in rim], 0.02, 8)
    for quad, tones in (
        ([(545, 364), (570, 368), (563, 406), (535, 398)], amber),
        ([(583, 373), (607, 379), (601, 420), (574, 411)], amber),
        ([(619, 384), (648, 393), (641, 436), (609, 425)], green),
        ([(660, 397), (690, 406), (684, 452), (651, 440)], amber),
        ([(704, 411), (738, 421), (732, 470), (695, 456)], green),
        ([(752, 426), (786, 436), (780, 488), (743, 474)], amber),
    ):
        gauges(k, rng, WING, quad, tones, 1.1)
    top = [(533, 339), (556, 327.6), (600, 335), (720, 358), (800, 374)]
    low = [(529, 342), (560, 346), (600, 357), (720, 391), (800, 415)]
    brow(WING, low, [point(u, v, d) for (u, v), d in zip(top, (5.0, 5.7, 5.2, 4.2, 3.7))], 0.14, 6)
    shelf = through((519, 414, 4.85), (640, 455, 3.95), (502, 425, 4.55))
    k.slab("Hull light", shelf, [(518, 412), (800, 513), (800, 544), (500, 428)], 0.05, 0.015)
    keys(k, shelf, [(517, 420), (554, 430), (547, 437), (511, 426)], 4)
    for i in range(16):
        u, v = 601 + i * 2.5, 454 + i * 0.95
        fin = [(u, v), (u + 1.3, v + 0.4), (u + 0.4, v + 4), (u - 0.9, v + 3.5)]
        k.slab("Ash", shelf, fin, 0.012, 0.002, 0.01)
    lip = through((500, 428, 4.52), (640, 482, 3.6), (500, 440, 4.55))
    k.slab("Violet steel", lip, [(499, 427), (800, 543), (800, 580), (560, 470), (499, 441)], 0.08, 0.02)
    under = through((500, 440, 4.9), (640, 480, 4.1), (500, 470, 4.9))
    k.slab("Soot", under, [(500, 438), (800, 540), (800, 600), (500, 520)], 0.05)


def tower(k):
    """Two displays share a leaning shell at the opening of the desk."""
    k.group = "Terminal foot"
    foot = through((440, 432, 4.75), (530, 458, 4.6), (440, 455, 4.75))
    k.slab(
        "Navy panel",
        foot,
        [(439, 420), (534, 440), (534, 474), (524, 476), (446, 451), (440, 446)],
        0.7,
        0.05,
    )
    k.slab("Violet steel", foot, [(528.6, 446), (530.6, 446), (530.6, 470), (528.6, 470)], 0.03, 0.006, 0.02)
    k.group = "Terminal shell"
    shell = [(440, 284), (452, 281), (513, 283), (522, 290), (513, 350), (505, 392), (493, 443), (478, 443)]
    shell += [(408, 418), (403, 411), (418, 368), (430, 325)]
    mouths = {
        "Traffic": (TOWER, [(446, 291), (513, 293), (506, 352), (441, 344)]),
        "Contracts": (HATCH, [(438, 358), (506, 363), (488, 422), (417, 399)]),
    }
    # The shell is a stack of cheeks and lintels around two deep openings.
    left = [shell[i] for i in (0, 11, 10, 9, 8)]
    cheek = [(416, 404), (436, 356), (440, 345), (446, 290)]
    k.slab("Pod grey", TOWER, [*left, *cheek], 0.4, 0.02)
    k.slab(
        "Pod grey",
        TOWER,
        [(513, 284), (522, 290), (513, 350), (505, 392), (493, 443), (486, 443), (512, 292)],
        0.4,
        0.02,
    )
    k.slab(
        "Pod grey", TOWER, [(440, 284), (452, 281), (513, 283), (518, 288), (514, 293), (445, 291)], 0.4, 0.02
    )
    k.slab("Pod grey", TOWER, [(438, 344), (508, 352), (506, 364), (434, 358)], 0.3, 0.02)
    k.slab("Soot", TOWER, [(446, 292), (512, 294), (490, 436), (412, 412)], 0.05, 0, -0.42)
    lid = through((445, 284, 5.23), (518, 286, 5.05), (500, 263, 5.95))
    crown = [(440, 285), (455, 270), (466, 263), (536, 262), (546, 270), (522, 291), (513, 284), (452, 281.6)]
    k.slab("Hull white", lid, crown, 0.1, 0.03, 0.04)
    hatch = [(476, 266), (514, 267), (505, 278), (466, 277)]
    k.frame("Ash dark", lid, hatch, shrink(hatch, 0.9), 0.02, 0.004, 0.05)
    side = through((522, 291, 5.05), (545, 268, 5.9), (508, 390, 4.75))
    flank = [(521, 291), (546, 268), (556, 280), (569, 305), (574, 330), (548, 334), (532, 343), (520, 372)]
    flank += [(513, 400), (503, 425), (497, 440), (506, 392), (514, 348)]
    k.slab("Pod grey", side, flank, 0.1, 0.02, 0.02)
    outer = [side.at(u, v, 0.06) for u, v in ((536, 262), (548, 270), (558, 281), (570, 305), (575, 330))]
    inner = [side.at(u, v, 0.06) for u, v in ((530, 268), (544, 274), (553, 284), (565, 308), (571, 331))]
    k.skin("Hull", outer, inner, (0, 0.1, 0), 0.015)
    window = [(540, 281), (554, 311), (529, 314), (532, 294)]
    k.slab("Soot", side, window, 0.02, 0, 0.026)
    k.slab("Ash dark", side, shrink(window, 1.1), 0.03, 0.01, 0.045)
    k.tube(
        "Hull white",
        [side.at(u, v, 0.05) for u, v in ((540, 281), (532, 294), (529, 314), (554, 311.6))],
        0.01,
        8,
    )
    k.box("Tube dim", side.at(567, 307, 0.1), (0.05, 0.04, 0.03), 0.008)
    # Rounded hoods keep the glass in shadow.
    for name, (plane, mouth) in mouths.items():
        glass, rear = SCREENS[name], plane.shifted(-0.2)
        hole = rounded(mouth, 0.1)
        k.frame(
            "Hull light",
            plane,
            rounded(patch(mouth, -0.05, -0.05, 1.05, 1.05), 0.1),
            hole,
            0.06,
            0.012,
            0.045,
        )
        ledge = rounded(patch(glass, -0.06, -0.06, 1.06, 1.06), 0.1)
        front = [plane.at(u, v, 0.03) for u, v in [*hole, hole[0]]]
        back = [rear.at(u, v, 0.02) for u, v in [*ledge, ledge[0]]]
        k.skin("Ash dark", front, back, (0, 0.012, 0))
        k.slab("Soot", rear, patch(glass, -0.2, -0.2, 1.2, 1.2), 0.02, 0, -0.012)
        k.frame("Charred", rear, patch(glass, -0.05, -0.05, 1.05, 1.05), glass, 0.03, 0.005, 0.035)
        k.slab("Screen", rear, glass, 0.012, 0, 0.012)
    sill = through((445, 345, 4.98), (505, 352, 4.8), (450, 341, 5.12))
    k.slab(
        "Hull white", sill, [(444, 344.6), (452, 342.4), (503, 347), (505, 353), (498, 354)], 0.03, 0.01, 0.02
    )
    keys(k, sill, [(463, 341), (497, 346), (494, 351), (460, 346)], 4, 0.05)
    apron = through((408, 412, 4.6), (490, 436, 4.4), (412, 402, 4.68))
    front = [(406, 408), (416, 402), (486, 425), (499, 424), (493, 443), (479, 443), (408, 418)]
    k.slab("Violet light", apron, front, 0.05, 0.02, 0.03)
    for j in range(6):
        for i in range(15):
            u, v = 432.4 + i * 2.06 - j * 0.6, 412 + j * 1.9 + i * 0.62
            cap = [(u, v), (u + 1.5, v + 0.45), (u + 1.1, v + 1.75), (u - 0.4, v + 1.3)]
            k.slab("Charred", apron, cap, 0.012, 0.002, 0.045)


def booth(k):
    """The pilot kiosk, and its twin at the far side of the walkway."""
    k.group = "Port shoulder"
    k.slab("Slate", facing(5.0), [(-140, 256), (21, 255), (23, 330), (20, 420), (-140, 426)], 0.4, 0.03)
    k.slab("Navy panel", facing(5.0), [(-140, 422), (20, 417), (20, 450), (-140, 474)], 0.4, 0.02, -0.02)
    k.slab("Walkway", facing(4.96), [(-140, 470), (20, 448), (20, 560), (-140, 560)], 0.4, 0.02)
    k.slab("Hull white", facing(4.98), [(-140, 248), (27, 249), (27, 254.6), (-140, 255)], 0.6, 0.02, 0.02)
    k.slab("Violet steel", facing(4.95), [(-140, 418), (20, 416), (20, 420), (-140, 424)], 0.05, 0.01)
    k.group = "Pilot kiosk"
    k.slab("Bronze", BOOTH, [(25, 251), (54, 251), (54, 366), (24, 366)], 0.1, 0.02, -0.03)
    k.slab("Ash dark", BOOTH, [(54, 251), (110, 251), (110, 366), (54, 366)], 0.2, 0.01, -0.05)
    k.slab("Hull", BOOTH, [(27, 247), (110, 247), (110, 252), (27, 252)], 0.4, 0.02, 0.02)
    k.slab("Bronze", BOOTH, [(62, 258), (107, 258), (107, 298), (62, 298)], 0.04, 0.02)
    k.slab("Ash dark", BOOTH, [(68, 260), (105, 260), (103, 270), (96, 279.6), (74, 276)], 0.05, 0.04, 0.05)
    eye = BOOTH.at(80, 272, 0.1)
    k.ball("Gunmetal", eye, 0.095)
    k.lathe("Lens", add(eye, (0.0, -0.075, -0.02)), "y", [(-0.02, 0.05), (0.02, 0.078)], 32, 0, False, 0.62)
    k.slab("Ash", BOOTH, [(86, 260), (101, 260), (98, 279), (92, 279)], 0.05, 0.02, 0.1)
    cabinet(k, BOOTH.shifted(0.12), SCREENS["Pilot"], (0.1, 0.07), 0.2, "Charred", "Ash", 0.05)
    k.slab("Ash light", BOOTH, [(56, 303.6), (59.6, 303.6), (59.6, 310), (56, 310)], 0.05, 0.01, 0.17)
    k.slab("Hull light", BOOTH, [(57, 347.8), (107, 349), (107, 350.6), (57, 349.6)], 0.14, 0.01, 0.17)
    k.slab("Ash dark", BOOTH, [(57, 351), (106.6, 351.6), (106.6, 366), (57, 365)], 0.1, 0.02, 0.1)
    # The curved cheek of the booth turns back toward the ports.
    a = [point(u, 252, d) for u, d in ((108, 5.02), (113, 5.1), (121, 5.45), (129, 6.0))]
    b = [point(u, v, d) for u, v, d in ((106, 412, 5.02), (117, 417, 5.1), (127, 398, 5.45), (136, 375, 6.0))]
    k.skin("Charred", a, b, (0.03, 0.09, 0), 0.02)
    k.skin(
        "Hull",
        [add(p, (0, -0.02, 0.03)) for p in a],
        [add(p, (0, -0.02, -0.03)) for p in a],
        (0.06, 0.12, 0),
        0.01,
    )
    knee = [blend(p, q, 0.79) for p, q in zip(a, b)]
    k.skin("Violet steel", knee, [add(q, (0, -0.04, 0)) for q in b], (0.03, 0.05, 0), 0.02)
    post = [(105, 389), (118, 389), (118, 418), (126, 431), (108, 441), (105, 430)]
    k.slab("Violet steel", facing(4.94), post, 0.05, 0.02)
    shelf = through((24, 366, 5.2), (106, 365, 5.2), (24, 378, 4.7))
    ledge = [(24, 364.6), (60, 363), (107, 365), (106, 378), (70, 373.6), (24, 377.6)]
    k.slab("Hull light", shelf, ledge, 0.05, 0.02)
    rng = Random(5)
    for i in range(20):
        for j in range(4):
            if rng.random() < 0.62:
                u, v = 61.6 + i * 2.15, 366.2 + j * 1.75 + i * 0.05
                tone = rng.choice(("Charred", "Charred", "Key lime"))
                k.slab(
                    tone, shelf, [(u, v), (u + 1.7, v), (u + 1.6, v + 1.2), (u - 0.1, v + 1.2)], 0.01, 0, 0.01
                )
    for d, low, high in (
        (
            4.68,
            [(23, 378.4), (62, 374.6), (100, 377), (107, 380)],
            [(23, 384), (62, 380), (100, 384), (107, 388)],
        ),
        (4.86, [(22, 404), (62, 398.6), (106, 405)], [(22, 408.6), (62, 404), (106, 411)]),
    ):
        a, b = ([point(u, v, d) for u, v in curve(path, 5)] for path in (low, high))
        k.skin("Violet steel", a, b, (0, 0.1, 0), 0.012)
    apron = [(22, 382), (62, 378), (106, 384), (106, 409), (62, 402), (22, 407)]
    k.slab("Navy panel", facing(4.9), apron, 0.1, 0.02)
    k.drum("Violet steel", point(29.6, 446, 4.75), 0.05, 0.16, count=24)
    k.ball("Violet light", point(29.6, 439, 4.75), 0.036, 18)
    for i in range(5):
        k.beam("Ash", point(22, 441 + 5 * i, 4.7), point(40, 441.8 + 5 * i, 4.7), 0.02, 0.02)

    k.group = "Starboard kiosk"
    for tone, lift, thick, quad in (
        ("Charred", -0.15, 0.5, [(529, 256), (571, 256), (571, 325), (529, 325)]),
        ("Hull white", 0, 0.7, [(528, 252.4), (571, 252.4), (571, 256), (530, 256)]),
        ("Hull light", 0.02, 0.6, [(571, 252.4), (612, 252.4), (628, 253), (628, 256), (571, 256)]),
        ("Hull", 0, 0.1, [(558, 256), (572, 256), (572, 318), (552, 318)]),
        ("Pod grey", 0.04, 0.1, [(572, 256), (598, 256), (598, 316), (572, 316)]),
        ("Charred", 0, 0.1, [(598, 256), (612, 256), (614, 316), (598, 316)]),
        ("Navy panel", 0.2, 0.4, [(565, 319), (614, 321), (616, 338), (580, 333), (565, 326)]),
        ("Soot", 0.22, 0.4, [(614, 318), (638, 318), (638, 336), (616, 338)]),
    ):
        k.slab(tone, STAND, quad, thick, 0.02, lift)
    eye = STAND.at(606.4, 265.4, 0.1)
    k.ball("Gunmetal", eye, 0.09, 24)
    k.lathe("Lens", add(eye, (0, -0.08, -0.02)), "y", [(-0.02, 0.05), (0.02, 0.075)], 32, 0, False, 0.62)
    # This gauge is part of the set. The program does not drive it.
    glass = [(594, 280), (613.6, 280), (613.6, 306), (598, 304)]
    k.slab("Charred", STAND, patch(glass, -0.08, -0.06, 1.08, 1.06), 0.1, 0.015, 0.05)
    k.slab("Soot", STAND, glass, 0.02, 0, 0.055)
    for i in range(8):
        s, t = 0.1 + 0.05 * (i % 3), 0.12 + i * 0.1
        k.slab("Glow green", STAND, patch(glass, s, t, 0.9 - 0.13 * (i % 2), t + 0.015), 0.004, 0, 0.06)
    for s in (0.3, 0.52, 0.76):
        k.slab("Glow green", STAND, patch(glass, s, 0.1, s + 0.03, 0.88), 0.004, 0, 0.059)
    a = [point(u, 254, d) for u, d in ((612, 8.6), (620, 8.7), (628, 9.0), (632, 9.6))]
    b = [point(u, v, d) for u, v, d in ((613, 330, 8.6), (622, 333, 8.7), (633, 326, 9.0), (636, 318, 9.6))]
    k.skin("Soot", a, b, (0.04, 0.1, 0), 0.02)
    shelf = through((572, 317, 8.7), (614, 318, 8.7), (572, 321, 8.3))
    k.slab("Hull light", shelf, [(571, 315), (614, 316), (614, 321), (572, 319)], 0.05, 0.01)
    for i in range(8):
        u = 596 + 2.2 * i
        k.slab("Key lime", STAND, [(u, 316.4), (u + 1.5, 316.4), (u + 1.5, 318.4), (u, 318.4)], 0.02, 0, 0.3)


def crane(k):
    """The folding instrument crane hangs from the crown of the room."""
    k.group = "Crane mast"
    k.slab("Ash dark", MAST, [(453, -30), (483, -30), (482, 27), (472, 32), (455, 27)], 0.45, 0.03)
    k.slab("Charred", MAST, [(459, -30), (464, -30), (464, 24), (459, 24)], 0.03, 0, 0.02)
    for u, r in ((465.6, 0.06), (472, 0.075), (479.4, 0.055)):
        k.tube("Gunmetal", [MAST.at(u, 20, 0.05), MAST.at(u + 0.8, 82, 0.05)], r, 16)
    for v in (36, 44, 52, 58, 70, 77):
        k.tube("Chrome", [MAST.at(462, v, 0.05), MAST.at(482, v, 0.05)], 0.055 if v % 3 == 0 else 0.035, 12)
    x, y, z = MAST.at(471, 112, -0.05)
    hub = [(-0.5, 0.05), (-0.36, 0.17), (-0.14, 0.28), (0.02, 0.29), (0.12, 0.16), (0.36, 0.14)]
    k.lathe("Charred", (x, y, z), "z", hub, 12, 0, False)
    rng = Random(7)
    for i in range(16):
        # Valve blocks crowd the slewing ring.
        a, h = tau * i / 16, rng.uniform(-0.2, 0.3)
        r = 0.2 + 0.12 * (h < 0.1)
        at = (x + r * cos(a), y + r * sin(a), z + h)
        tone = rng.choice(("Charred", "Arm", "Ash dark", "Gunmetal"))
        k.box(tone, at, (rng.uniform(0.06, 0.16), 0.12, rng.uniform(0.06, 0.2)), 0.012, a)
    for i in range(6):
        c, s = cos(tau * i / 6), sin(tau * i / 6)
        a, b = (x + 0.2 * c, y + 0.2 * s, z + 0.1), (x + 0.1 * c, y + 0.1 * s, z - 0.48)
        k.beam("Charred", a, b, 0.05, 0.05, 0.01)
    k.group = "Crane ring"
    loop = [
        (420, 91),
        (450, 83),
        (482, 79),
        (520, 78),
        (556, 81),
        (582, 86),
        (592, 92),
        (588, 99),
        (577, 128),
    ]
    loop += [(560, 136), (538, 142), (500, 148), (460, 152), (425, 152), (392, 148), (370, 140), (361, 130)]
    loop = curve([*loop, (363, 120), (374, 109), (394, 99), (420, 91)], 6)
    k.tube("Polished", [CRANE.at(*p) for p in loop], 0.042, 14)
    k.tube("Ash dark", [CRANE.at(u, v + 5, -0.04) for u, v in loop[:38]], 0.05, 10)
    for path, tone, r in (
        ([(366, 122), (384, 112), (410, 103), (440, 97)], "Ash", 0.06),
        ([(576, 129), (590, 122), (598, 112), (603, 104)], "Polished", 0.045),
    ):
        k.tube(tone, [CRANE.at(u, v, 0.03) for u, v in curve(path, 5)], r, 12)
    k.group = "Crane arms"
    port, low = through((380, 118, 6.7), (246, 167, 6.3), (372, 93, 6.7)), facing(7.6)
    star = through((565, 100, 6.6), (645, 108, 5.7), (603, 50, 6.3))
    dive = through((562, 133, 7.0), (650, 170, 6.0), (580, 126, 7.0))
    boom = [(383, 117), (344, 121), (322, 131), (286, 147), (262, 158), (246, 162), (243, 166), (247, 170.4)]
    boom += [(262, 165), (322, 149), (380, 132)]
    blade = [
        (231.6, 127),
        (236, 124.6),
        (239.4, 126),
        (246, 140),
        (253, 159),
        (248, 167),
        (244, 161),
        (235, 142),
    ]
    mount = [(571, 62), (603, 51), (608, 60), (611, 70), (619, 82), (650, 88), (760, 92), (760, 118)]
    mount += [(650, 108), (562, 100), (566, 84)]
    for plane, tone, thick, outline in (
        (port, "Arm", 0.35, [(349, 93), (373, 93), (383, 116), (344, 123)]),
        (port, "Arm", 0.22, boom),
        (port, "Arm light", 0.04, [(322, 135), (290, 149), (320, 143), (372, 127), (372, 121)]),
        (port, "Arm light", 0.08, blade),
        (port, "Hull light", 0.03, [(354, 96), (371, 96.6), (371, 99), (354, 98.6)]),
        (
            low,
            "Arm",
            0.18,
            [
                (374, 142),
                (398, 146),
                (388, 158),
                (376, 170),
                (340, 199.4),
                (333, 200),
                (346, 184),
                (366, 162),
            ],
        ),
        (low, "Arm light", 0.05, [(380, 150), (392, 150), (372, 170), (346, 192)]),
        (
            low,
            "Arm",
            0.12,
            [(326, 172), (334, 170), (341, 189), (346, 184), (340, 199.4), (333, 200), (326, 190)],
        ),
        (low, "Hull light", 0.03, [(328.6, 170), (334.6, 170), (340.6, 189), (334, 191)]),
        (star, "Arm", 0.4, mount),
        (star, "Hull light", 0.04, [(573, 64), (603, 52), (603, 56), (575, 66)]),
        (star, "Soot", 0.1, [(560, 97), (650, 101), (760, 110), (760, 118), (650, 108), (566, 104)]),
        (star, "Hull light", 0.06, [(604, 58), (607, 57.6), (612, 71), (620, 82), (616, 82.6), (609, 73)]),
        (
            dive,
            "Arm",
            0.16,
            [(562, 131), (580, 126), (592, 133), (614, 146), (740, 212), (736, 224), (566, 141)],
        ),
        (dive, "Ash", 0.03, [(576, 131), (586, 132), (650, 164), (646, 165)]),
        (MAST, "Arm", 0.14, [(469, 140), (487, 140), (489, 200), (480.6, 201.6)]),
        (MAST, "Hull", 0.03, [(476, 150), (484, 150), (485, 170), (479, 170)]),
        (MAST, "Hull light", 0.05, [(486, 170), (488.4, 172), (489.6, 198), (487.4, 198)]),
    ):
        k.slab(tone, plane, outline, thick, 0.018, 0.032 if thick < 0.1 else 0.02)
    for a, b, r, tone in (
        ((358, 88), (406, 62), 0.045, "Polished"),
        ((486, 28.4), (597, 47), 0.05, "Polished"),
        ((492, 31), (516, 36), 0.085, "Charred"),
        ((590, 46.6), (600, 48), 0.09, "Gunmetal"),
        ((485, 33), (518, 57), 0.085, "Arm"),
        ((518, 57), (553, 81), 0.03, "Ash light"),
        ((454, 38), (468, 29), 0.07, "Polished"),
        ((426, 114.4), (458, 115.4), 0.05, "Polished"),
        ((480, 114), (510, 104.6), 0.075, "Polished"),
        ((482, 121), (510, 118), 0.05, "Ash"),
        ((430, 126), (460, 126), 0.06, "Ash"),
        ((436, 137), (458, 130), 0.05, "Ash dark"),
        ((409.6, 136), (409.6, 153), 0.06, "Polished"),
    ):
        k.tube(tone, [MAST.at(*a), MAST.at(*b)], r, 16)
    for u, v in ((358, 88), (486, 30), (597, 47), (485, 41), (562, 98), (576, 128), (398, 146)):
        k.drum("Gunmetal", MAST.at(u, v, 0.03), 0.075, 0.16, "y", 0.01, 24)
        k.drum("Polished", MAST.at(u, v, 0.1), 0.035, 0.08, "y", 0.006, 18)
    k.group = "Crane junctions"
    rng = Random(12)
    for u0, v0, u1, v1, d in ((406, 104, 432, 140, 7.2), (446, 87, 478, 121, 6.9), (506, 93, 536, 137, 7.0)):
        face = facing(d)
        body = rounded([(u0, v0 + 2), (u1, v0), (u1 + 2, v1 - 8), (u0 + 4, v1)], 0.16)
        k.slab("Charred", face, body, 0.4, 0.03)
        for _ in range(22):
            w, h = rng.choice(((14, 5), (9, 9), (5, 14), (6, 5), (4, 3), (11, 3)))
            u, v = rng.uniform(u0 + 1, u1 - w + 3), rng.uniform(v0 + 3, v1 - h - 1)
            lean = rng.uniform(-1, 1)
            tone = rng.choice(("Charred", "Charred", "Arm", "Arm", "Ash dark", "Navy panel", "Gunmetal"))
            part = [(u, v), (u + w, v + lean), (u + w, v + h + lean), (u, v + h)]
            k.slab(tone, face, part, 0.12, 0.014, rng.uniform(0.03, 0.16))
        clip = [(u0 + 3, v0 + 0.4), (u1 - 6, v0 - 1), (u1 - 6, v0 + 0.8), (u0 + 3, v0 + 2)]
        k.slab("Polished", face, clip, 0.1, 0.01, 0.08)
    near = facing(6.75)
    for path in (
        [(382, 114), (385, 124), (389, 136), (395, 139), (400, 134), (401, 122), (405, 115)],
        [(400, 138), (403, 146), (407, 157), (412, 157), (415, 150), (414, 140)],
        [(534, 98), (541, 98), (544, 106), (546, 116), (552, 117), (556, 111), (558, 98), (559, 90)],
        [(536, 126), (538, 138), (542, 146), (548, 143), (551, 132), (552, 122), (557, 120)],
        [(458, 98), (459, 112), (462, 120)],
        [(463, 98), (465, 112), (468, 121)],
    ):
        for shift, r, tone in ((0, 0.024, "Charred"), (1.7, 0.017, "Hose teal"), (-1.6, 0.013, "Chrome")):
            k.tube(
                tone, [near.at(u + shift, v + 0.5 * shift, 0.02 * shift) for u, v in curve(path, 6)], r, 10
            )
    k.group = "Chart display"
    board = through((405, 22, 6.5), (452, 8, 6.2), (407, 93, 6.45))
    k.slab("Hull", board, [(405, 21), (450, 7.6), (456, 82), (407, 93)], 0.16, 0.02)
    k.slab("Hull white", board, [(451, 8), (453, 8.6), (460, 83), (457, 84)], 0.2, 0.01, 0.01)
    cabinet(k, board.shifted(0.03), SCREENS["Map"], (0.035, 0.035), 0.05, "Ash dark", "Ash", 0.02)
    k.slab("Hull light", board, [(414, 80), (448, 73), (448, 74.4), (414, 81.4)], 0.02, 0.004, 0.03)


def stars(k):
    """Sparse points of light behind the ports."""
    rng = Random(44)
    k.group = "Deep space"
    far = facing(160)
    for _ in range(170):
        u, v = rng.uniform(-140, 760), rng.uniform(80, 300)
        r = rng.choice((0.13, 0.13, 0.17, 0.17, 0.24))
        tone = rng.choice(("Star", "Star dim", "Star dim"))
        k.slab(tone, far, [(u - r, v), (u, v - r), (u + r, v), (u, v + r)], 0.01)


def headquarters():
    kit = Set()
    for part in (ceiling, drum, columns, chutes, pod, walkway, well, desk, tower, booth, crane, stars):
        part(kit)
    return kit

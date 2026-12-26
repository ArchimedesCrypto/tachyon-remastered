"""Bora dispatch room. An original outpost set for a fixed camera.

The outpost keeps the layout that players know: a camouflaged command console
on an oil-stained deck, amber service pits under open gratings, a railed ramp,
a barred blast door, a recessed trade desk and slit ports under a rust-red
roof. Every part is modeled here, and no retail artwork is used.
"""

from math import pi, sin
from random import Random

from .concourse import cabinet
from .fittings import (
    bead,
    crate,
    grille,
    heavens,
    keyboard,
    lens,
    level,
    levers,
    plates,
    ragged,
    rivets,
    rod,
    span,
)
from .galspan_room import rounded
from .sightline import FLOOR, Set, add, blend, curve, facing, patch, point, shrink, through, upright

# Corners of the live glass, clockwise from the top left, in the 640 by 480
# station layout. Each display stays dark until the game draws on it.
SCREENS = {
    "Map": ((299, 247), (354, 245), (353, 307), (299, 309)),
    "Network": ((381, 240), (419, 239), (418, 281), (381, 282)),
    "News": ((300, 174), (329, 174), (329, 203), (300, 203)),
    "Pilot": ((15, 163), (47, 162), (47, 191), (16, 194)),
    "Contracts": ((581, 184), (632, 186), (630, 227), (579, 221)),
}
SIGNS = ()

APRON = through((100, 312, 11.16), (500, 312, 11.16), (320, 250, 17.0))


def ground(u, v, lift=0.0):
    """Level around the console, then a gentle climb toward the hull."""
    return (APRON if v < 312 else FLOOR).at(u, v, lift)


PORT = upright(ground(-220, 304), ground(84, 254))
GATE = upright(ground(84, 254), ground(286, 250))
BAY = upright(ground(286, 250), ground(452, 247))
EXIT = upright(ground(452, 247), ground(548, 247))
STAR = upright(ground(548, 247), ground(860, 306))
NICHE = upright(ground(556, 296), ground(660, 322))
ROOF = level(8.1)
PIPES = level(7.75)
TABLE = level(1.0)
# Ceiling lamps: column, row, depth, radius
LAMPS = (
    (60, 47.5, 9.6, 0.21),
    (87.5, 75, 13.6, 0.21),
    (307, 81.5, 14.6, 0.2),
    (365, 60, 9.4, 0.18),
    (486, 13, 9.0, 0.27),
    (492.5, 87.5, 15.0, 0.19),
    (604, 70, 10.5, 0.2),
    (20, 143.5, 12.4, 0.08),
    (42, 143.5, 12.6, 0.08),
    (582, 149, 11.4, 0.09),
    (631, 149.5, 10.4, 0.1),
)


def roof(k):
    """Rust-red sheets show above a net of black pipework."""
    rng = Random(51)
    k.group = "Roof sheets"
    k.slab("Oil black", level(8.4), [(-300, -120), (940, -120), (940, 84), (-300, 84)], 0.1)
    for v0, v1 in ((-90, -46), (-45, -9), (-8, 12), (13, 29), (30, 43), (44, 54), (55, 64)):
        u = -260.0
        while u < 900:
            w = rng.uniform(44, 96)
            tone = rng.choice(("Roof rust", "Roof rust", "Roof rust", "Roof brown", "Roof orange"))
            lean = rng.uniform(-4, 4)
            quad = [(u + lean, v0), (u + w + lean - 1.2, v0), (u + w - 1.2, v1), (u, v1)]
            k.slab(tone, ROOF, quad, 0.04, 0.008, rng.uniform(0, 0.05))
            u += w
    for quad in (
        [(262, 5), (297, 7), (298, 14), (255, 12)],
        [(253, 15), (298, 17), (314, 29), (248, 25)],
        [(252, 38), (290, 40), (298, 34), (302, 38), (292, 45), (250, 44)],
        [(470, 26), (512, 30), (530, 40), (460, 39), (447, 45)],
        [(460, 48), (505, 46), (515, 49), (490, 55), (460, 54)],
        [(520, 20), (562, 8), (567, 26), (512, 26)],
        [(488, 20), (511, 20), (511, 26), (486, 26)],
        [(690, 6), (735, 8), (748, 20), (684, 18)],
        [(-60, 20), (-14, 18), (-6, 30), (-66, 32)],
    ):
        k.slab("Roof slate", ROOF, quad, 0.12, 0.02, 0.1)
    k.group = "Pipe net"
    for a, b, r in (
        ((60, 1), (395, 21), 0.075),
        ((130, 26), (250, 33), 0.07),
        ((304, 35), (356, 38), 0.07),
        ((137, 42), (318, 50), 0.07),
        ((236, -4), (200, 47), 0.075),
        ((384, -3), (283, 60), 0.09),
        ((535, 4), (780, 20), 0.075),
        ((474, 26), (625, 35), 0.075),
        ((660, 2), (520, 41), 0.08),
        ((424, 41), (456, 43), 0.06),
        ((514, 45), (563, 49), 0.06),
        ((420, 54), (517, 59), 0.06),
        ((459, 57), (430, 64), 0.06),
        ((205, 56), (219, 33), 0.05),
        ((302, 40), (299, 62), 0.05),
        ((252, 48), (254, 60), 0.05),
        ((153, 28), (154, 56), 0.05),
        ((207, 4), (205, 50), 0.05),
        ((590, 20), (780, 40), 0.07),
        ((720, -10), (650, 30), 0.07),
        ((-150, 2), (60, 1), 0.07),
        ((-150, 34), (20, 30), 0.07),
    ):
        k.tube("Oil black", [PIPES.at(*a), PIPES.at(*b)], r, 12)
        if abs(a[1] - b[1]) < 30:
            k.tube("Roof edge", [add(PIPES.at(*p), (0, 0, 0.09)) for p in (a, b)], r * 0.6, 8)
    k.group = "Roof ducts"
    # A smooth duct drops out of the roof and runs along the ports.
    path = curve([(143, 17), (158, 16), (170, 24), (176, 42), (186, 56), (206, 64), (240, 66)], 7)
    k.tube("Duct dark", [facing(12.3).at(*p) for p in path], 0.23, 28)
    k.tube("Duct dark", [point(232, 66, 12.3), point(330, 69, 12.6), point(462, 73, 12.6)], 0.19, 28)
    k.tube("Duct dark", [point(462, 73, 12.6), point(640, 74, 13.6), point(860, 60, 13.0)], 0.13, 20)
    for u, v in ((236, 66), (298, 68), (352, 70), (414, 72)):
        k.tube("Oil black", [point(u, v, 12.4), point(u + 5, v + 0.2, 12.4)], 0.235, 28)
    hood = [(420, 58), (471, 55), (462, 72), (454, 79), (300, 74), (330, 62)]
    k.slab("Roof slate", facing(12.95), hood, 0.4, 0.05)
    hose = curve([(470, -12), (440, 7), (420, 18), (396, 34), (372, 43), (335, 47)], 16)
    k.tube("Hose slate", [facing(9.8).at(*p) for p in hose], 0.075, 14, 0.16)
    k.slab("Roof slate", facing(10.2), [(317, 46), (326, 42), (343, 42), (343, 57), (317, 58)], 0.4, 0.03)
    k.group = "Roof beams"
    for tone, d, thick, outline in (
        ("Oil black", 9.4, 0.4, [(42, -20), (58, -20), (102, 73), (96, 78), (80, 58)]),
        ("Beam brown", 9.9, 0.5, [(-200, -60), (40, -20), (76, 50), (60, 58), (-200, 40)]),
        ("Olive wall", 10.6, 0.3, [(-240, 20), (-6, 44), (16, 64), (4, 78), (-240, 96)]),
        (
            "Oil black",
            13.4,
            0.5,
            [(92, 58), (640, 57), (860, 40), (860, 60), (560, 82), (460, 82), (100, 73)],
        ),
        ("Oil black", 10.4, 0.5, [(400, -14), (450, -14), (438, 4), (350, 42), (340, 42)]),
        (
            "Beam brown",
            10.0,
            0.4,
            [(470, -14), (500, -14), (446, 24), (352, 65), (324, 68), (330, 60), (372, 46)],
        ),
        (
            "Beam brown",
            11.2,
            0.3,
            [(860, -24), (640, 34), (500, 62), (460, 70), (500, 70), (640, 43), (860, -6)],
        ),
        ("Oil black", 11.4, 0.5, [(860, -8), (640, 42), (510, 68), (508, 82), (640, 63), (860, 24)]),
        ("Beam brown", 11.0, 0.3, [(860, 22), (640, 62), (540, 81), (550, 84), (640, 68), (860, 30)]),
        # Sheets between the port rafter and the first duct.
        ("Roof brown", 10.9, 0.1, [(66, -14), (128, -14), (128, 24), (80, 26)]),
        ("Roof rust", 10.7, 0.1, [(79, 27), (130, 31), (132, 42), (90, 42)]),
        ("Roof orange", 10.6, 0.1, [(78, 28), (89, 44), (88, 58), (80, 47)]),
        ("Roof orange", 10.8, 0.1, [(143, 8), (147, 9), (131, 42), (129, 32)]),
        ("Beam brown", 10.5, 0.1, [(88, 43), (134, 43), (136, 57), (98, 59)]),
    ):
        k.slab(tone, facing(d), outline, thick, 0.02)
    k.group = "Roof lamps"
    for u, v, d, r in LAMPS:
        lens(k, u, v, d, r)


def ports(k, plane, name, wall, recess, slit, sill, jambs=()):
    """A wall bay with a deep black recess, a slit port and a pale sill."""
    k.group = name
    k.frame("Outpost wall", plane, wall, recess, 0.3, 0.02)
    k.frame("Oil black", plane, patch(recess, -0.04, -0.1, 1.04, 1.1), slit, 0.1, 0, -0.32)
    k.frame("Olive dark", plane, patch(recess, -0.012, -0.05, 1.012, 1.05), recess, 0.35, 0.01, 0.03)
    k.slab("Outpost trim", plane, sill, 0.3, 0.025, 0.16)
    for jamb in jambs:
        k.slab("Outpost trim", plane, jamb, 0.24, 0.025, 0.1)


def strip(k, plane, path, width, glow="Strip olive"):
    """A yellowed light pipe in a steel channel."""
    left = [(u - width / 2, v) for u, v in path]
    right = [(u + width / 2, v) for u, v in path]
    for i in range(len(path) - 1):
        quad = [left[i], right[i], right[i + 1], left[i + 1]]
        k.slab("Olive dark", plane, patch(quad, -0.55, 0, 1.55, 1), 0.2, 0.02, 0.17)
        k.slab("Oil black", plane, patch(quad, -0.12, 0, 1.12, 1), 0.02, 0, 0.176)
        k.slab(glow, plane, quad, 0.04, 0.01, 0.2)


def arch(k, plane, outer, inner, lift=0.3):
    """A thick mottled door surround with a chamfered throat."""
    mid = [blend(a, b, 0.45) for a, b in zip(outer, inner)]
    k.frame("Outpost trim", plane, outer, mid, 0.35, 0.02, lift)
    front = [plane.at(u, v, lift - 0.02) for u, v in mid]
    back = [plane.at(u, v, 0.02) for u, v in inner]
    down = [(a, b, add(b, plane.normal, -0.1), add(a, plane.normal, -0.1)) for a, b in zip(front, back)]
    k.loft("Camo dark", down, 0, True)


def hull(k):
    """Five bays of olive plate, black recesses and slit ports."""
    ports(
        k,
        PORT,
        "Port wall",
        [(-260, 60), (84, 66), (84, 262), (-260, 330)],
        [(-140, 78), (68, 80), (69, 108), (-150, 107)],
        [(-140, 79), (57, 80.5), (57, 91.5), (-140, 88)],
        [(-260, 106), (86, 109), (108, 120), (-260, 117)],
    )
    k.slab("Oil black", PORT, [(-150, 74), (40, 76), (29, 90), (4, 112), (-150, 112)], 0.05, 0, 0.12)
    corner = [(34, 72), (72, 73), (72, 76), (36, 76), (4, 106), (-4, 106)]
    k.slab("Outpost trim", PORT, corner, 0.12, 0.02, 0.24)
    k.slab("Olive light", PORT, [(28, 57), (52, 57), (70, 72), (36, 72)], 0.1, 0.02, 0.2)
    ports(
        k,
        GATE,
        "Gate wall",
        [(84, 66), (286, 74), (286, 264), (84, 264)],
        [(136, 76), (268, 80), (265, 113.5), (138, 111)],
        [(136.5, 77), (265, 80.6), (262.6, 99), (137.5, 96)],
        [(106, 111), (268, 113.6), (279, 121.6), (108, 120)],
        ([(105, 74), (135, 75), (137, 112), (108, 112)], [(270, 80), (283, 80), (278, 121), (265, 114)]),
    )
    ports(
        k,
        BAY,
        "Loading bay wall",
        [(286, 72), (452, 78), (452, 264), (286, 264)],
        [(322, 80), (438, 85), (425, 116), (315, 114)],
        [(322, 82.4), (426, 85.8), (420, 103), (318, 99.6)],
        [(297, 114), (432, 116), (445, 124), (297, 123)],
        ([(303, 81), (320, 82), (313, 115), (297, 122)], [(439, 85), (460, 86), (445, 124), (427, 117)]),
    )
    ports(
        k,
        EXIT,
        "Exit wall",
        [(452, 78), (556, 78), (556, 262), (452, 262)],
        [(488, 92), (520, 92), (536, 115.6), (482, 115.6)],
        [(490, 94), (519, 93.6), (524, 101), (488, 102)],
        [(464, 116), (542, 116), (553, 124), (459, 124)],
        ([(480, 88), (489, 90), (482, 117), (466, 122)], [(519, 90), (526, 90), (548, 122), (538, 118)]),
    )
    ports(
        k,
        STAR,
        "Starboard wall",
        [(548, 80), (860, 20), (860, 330), (548, 262)],
        [(556, 83), (800, 44), (800, 100), (578, 115)],
        [(578, 80), (800, 42), (800, 82), (591, 98.6)],
        [(575, 115), (860, 96), (860, 108), (578, 123.6)],
        ([(547, 83), (556, 82), (580, 123), (571, 121)],),
    )
    k.group = "Wall panels"
    rng = Random(8)
    for plane, quad in (
        (PORT, [(-240, 124), (84, 122), (84, 254), (-240, 310)]),
        (GATE, [(84, 124), (118, 124), (114, 250), (84, 254)]),
        (BAY, [(286, 126), (322, 126), (322, 250), (286, 250)]),
        (EXIT, [(545, 126), (556, 126), (556, 248), (545, 248)]),
        (STAR, [(552, 128), (860, 120), (860, 300), (552, 246)]),
    ):
        plates(k, rng, plane, quad, 5, 5, ("Olive dark", "Outpost wall", "Oil black"), 0.02, 0.7)
    k.group = "Light pipes"
    strip(k, GATE, [(91.5, 77), (95, 118)], 11.5, "Strip lit")
    strip(k, GATE, [(96.5, 118), (100, 190), (102, 248)], 11.5)
    strip(k, BAY, [(295.5, 85), (290.5, 119)], 9, "Strip lit")
    strip(k, BAY, [(289.5, 122), (290, 212)], 9)
    strip(k, EXIT, [(474, 90), (460, 120)], 8, "Strip lit")
    strip(k, EXIT, [(458.5, 123), (456, 235)], 7)
    strip(k, EXIT, [(531, 88), (556, 124)], 3.4)
    for plane, quad in (
        (GATE, [(87.5, 98), (100, 98), (101, 103.6), (88, 103.6)]),
        (GATE, [(89, 107), (101, 107), (102, 112), (90, 112)]),
        (GATE, [(94, 188.2), (106, 188.2), (106, 191.4), (94, 191.4)]),
        (BAY, [(289, 103), (299, 103), (298, 107.6), (288, 107.6)]),
        (BAY, [(287.4, 111), (297.6, 111), (296.8, 115.6), (286.4, 115.6)]),
        (EXIT, [(464, 106.4), (471, 106.4), (472, 110.8), (462, 110.8)]),
        (EXIT, [(461, 114), (467.4, 114), (468.4, 118.6), (458.4, 118.6)]),
        (EXIT, [(542.6, 105), (545.6, 105), (549, 109.8), (541, 109.8)]),
        (EXIT, [(550, 113), (552.6, 113), (555.4, 117.4), (547.4, 117.4)]),
        (EXIT, [(452.4, 184), (461.8, 184), (461.8, 187), (452.4, 187)]),
        (PORT, [(11, 95.6), (14.6, 94.6), (16, 97), (12, 98.6)]),
        (PORT, [(1, 105.4), (4.6, 104), (6, 106.6), (2, 108)]),
    ):
        k.slab("Spot lamp", plane, quad, 0.06, 0.012, 0.3)


def score(k, tone, plane, a, b, width=0.45, lift=0.03, thick=0.01):
    """A narrow line between two layout positions, at any angle."""
    n = add(b, a, -1)
    size = (n[0] ** 2 + n[1] ** 2) ** 0.5
    w = (-n[1] / size * width, n[0] / size * width)
    k.slab(tone, plane, [add(a, w), add(b, w), add(b, w, -1), add(a, w, -1)], thick, 0, lift)


def gate(k):
    """The barred blast door under its green lamp."""
    k.group = "Gate surround"
    outer = [(113, 252), (117, 188), (128, 154), (142, 134), (160, 126)]
    outer += [(240, 126), (257, 140), (267, 164), (269, 200), (269, 250)]
    inner = [(137, 252), (136, 200), (146, 162), (156, 146), (171, 139)]
    inner += [(231, 139), (243, 144), (250, 156), (252, 200), (252, 250)]
    arch(k, GATE, outer, inner)
    k.slab("Rust brown", GATE, [(158, 121), (236, 122), (246, 129), (150, 128)], 0.4, 0.03, 0.4)
    k.group = "Gate leaf"
    k.slab("Gate steel", GATE, inner, 0.1, 0.01, 0.03)
    for a, b in (
        ((168, 140), (138, 238)),
        ((174, 147), (252, 149)),
        ((169, 167), (250, 166)),
        ((172, 204), (246, 205)),
        ((153, 222), (246, 220)),
        ((176, 238), (252, 236)),
        ((174, 147), (173, 244)),
        ((245, 150), (245, 243)),
        ((190, 220), (190, 246)),
        ((228, 150), (228, 188)),
    ):
        score(k, "Oil black", GATE, a, b, 0.45, 0.034)
    rng = Random(61)
    for _ in range(26):
        u, v = rng.uniform(150, 238), rng.uniform(146, 238)
        w, h = rng.choice(((9, 3), (4, 4), (14, 2), (3, 8)))
        k.slab("Gate steel", GATE, [(u, v), (u + w, v), (u + w, v + h), (u, v + h)], 0.03, 0.005, 0.045)
    k.stripes("Gate ochre", GATE, [(168, 175), (244, 175), (207, 218)], 14, 0.5, (1, -0.42), 0.036)
    k.group = "Gate lock"
    outer = curve([(176, 140), (194, 151), (207, 167), (214, 186), (217, 206), (217.6, 231)], 6)
    inner = curve([(181, 139), (199, 149), (212, 165), (219.6, 185), (222.4, 206), (223, 231)], 6)
    outer, inner = ([GATE.at(u, v, 0.16) for u, v in path] for path in (outer, inner))
    k.skin("Rust steel", outer, inner, (0, 0.14, 0), 0.012)
    bar = [(136, 188.6), (189, 188.6), (189, 200), (166, 203), (150, 206.6), (137, 211)]
    k.slab("Rust steel", GATE, bar, 0.14, 0.02, 0.22)
    rivets(k, "Gunmetal", GATE, (140, 192), (188, 192), 7, 0.022, 0.22)
    k.tube("Raw steel", [GATE.at(188, 194, 0.17), GATE.at(236, 194, 0.17)], 0.075, 16)
    for tone, lift, quad in (
        ("Rust steel", 0.3, [(214, 185), (220, 185), (220, 205), (214, 205)]),
        ("Rust steel", 0.3, [(219, 189), (226, 189), (227, 199), (223, 204), (219, 200)]),
        ("Rust steel", 0.26, [(226, 192), (241, 192), (241, 205), (234, 205), (226, 199)]),
        ("Olive dark", 0.24, [(232.6, 187), (238.6, 187), (238.6, 214), (232.6, 214)]),
    ):
        k.slab(tone, GATE, quad, 0.14, 0.02, lift)
    k.drum("Raw steel", GATE.at(217, 194, 0.33), 0.1, 0.08, "y", 0.01, 24)
    k.group = "Gate lamp"
    k.slab("Olive dark", GATE, [(185, 130.6), (225, 130.6), (225, 139), (185, 139)], 0.3, 0.02, 0.36)
    lamp = [(187.6, 132.6), (222.4, 132.6), (222.4, 136.4), (187.6, 136.4)]
    k.slab("Gate lamp", GATE, lamp, 0.06, 0.015, 0.41)
    k.group = "Gate sill"
    k.slab("Rust dark", APRON, [(126, 251), (262, 247), (274, 260), (108, 264)], 0.3, 0.02, 0.05)


def cargo(k):
    """An open loading bay and the exit hatch."""
    k.group = "Bay surround"
    outer = [(306, 250), (306, 170), (312, 146), (324, 131), (340, 126)]
    outer += [(424, 126), (440, 133), (449, 150), (452, 180), (452, 249)]
    inner = [(322, 250), (322, 170), (324, 150), (330, 144), (340, 141)]
    inner += [(412, 141), (420, 145), (425, 156), (426, 180), (426, 249)]
    arch(k, BAY, outer, inner)
    k.group = "Loading bay"
    for tone, lift, thick, quad in (
        ("Oil black", 0.012, 0.05, [(326, 143), (424, 143), (424, 249), (326, 249)]),
        ("Bay violet", 0.03, 0.02, [(326, 143), (386, 143), (386, 214), (326, 214)]),
        ("Slate", 0.06, 0.05, [(326, 158), (386, 158), (386, 161), (326, 161)]),
        ("Slate", 0.06, 0.05, [(341, 143), (342.6, 143), (342.6, 212), (341, 212)]),
        ("Slate", 0.06, 0.05, [(356, 143), (357.6, 143), (357.6, 212), (356, 212)]),
        ("Slate", 0.06, 0.05, [(371, 143), (372.6, 143), (372.6, 212), (371, 212)]),
        ("Bay violet", 0.12, 0.2, [(386, 142), (392, 142), (392, 214), (386, 214)]),
        ("Rust brown", 0.1, 0.1, [(392, 143), (415, 143), (414, 152), (396, 150)]),
        ("Bay ember", 0.1, 0.05, [(396, 150.5), (413.4, 152.6), (412, 214), (395, 212)]),
        ("Olive light", 0.16, 0.1, [(414, 144), (424, 146), (424, 249), (413, 249)]),
        ("Rust dark", 0.2, 0.3, [(330, 211), (412, 211), (412, 216), (330, 216)]),
    ):
        k.slab(tone, BAY, quad, thick, 0.01, lift)
    for v in (165, 181, 197):
        k.slab(
            "Rust brown", BAY, [(396, v), (413, v + 0.4), (413, v + 1.6), (396, v + 1.2)], 0.05, 0.01, 0.12
        )
    for i, v in enumerate((180, 186.6, 193.2, 199.8)):
        box = [(374, v), (394 - i % 2, v), (394, v + 5.8), (374, v + 5.8)]
        k.slab(("Ochre worn", "Slate worn")[i % 2], BAY, box, 0.3, 0.03, 0.22)
    for u, v, r in ((372.6, 148.6, 0.05), (379, 150.6, 0.055), (388.4, 153, 0.09), (418.6, 158, 0.13)):
        k.ball("Bay lamp", BAY.at(u, v, 0.3), r, 16)
    k.group = "Exit surround"
    outer = [(472, 249), (472, 164), (474, 148), (482, 136), (494, 130)]
    outer += [(526, 130), (538, 136), (545, 148), (546, 164), (546, 249)]
    inner = [(482, 249), (482, 166), (483, 154), (488, 147), (496, 144)]
    inner += [(522, 144), (530, 148), (535, 156), (536, 166), (536, 249)]
    arch(k, EXIT, outer, inner)
    k.group = "Exit hatch"
    k.slab("Hatch steel", EXIT, [(483, 150), (531, 150), (529, 241), (481, 239)], 0.1, 0.02, 0.05)
    k.slab("Olive wall", EXIT, [(530, 147), (536, 152), (536, 200), (529, 214)], 0.1, 0.02, 0.1)
    for a, b, w in (
        ((493, 163), (500.4, 188), 0.7),
        ((500, 201.6), (490, 225), 0.8),
        ((510, 201.6), (517, 225), 0.4),
        ((483, 194), (529, 195), 0.3),
        ((483, 160), (531, 160.6), 0.3),
        ((499.6, 201.4), (510, 201.4), 1.3),
    ):
        score(k, "Oil black", EXIT, a, b, w, 0.062)
    k.slab("Slate worn", EXIT, [(492, 231.8), (516, 233.6), (516, 234.8), (492, 233)], 0.04, 0.008, 0.08)
    k.slab("Slate worn", EXIT, [(499, 185), (501.4, 185), (501.4, 190), (499, 190)], 0.05, 0.01, 0.09)
    k.slab("Rust dark", EXIT, [(493, 144), (520, 144), (520, 151), (493, 151)], 0.12, 0.02, 0.18)
    k.slab("Exit sign", EXIT, [(495, 145.4), (518, 145.4), (518, 149.6), (495, 149.6)], 0.03, 0.006, 0.2)
    for u in (498, 502, 508, 512):
        k.slab(
            "Rust dark",
            EXIT,
            [(u, 146.4), (u + 2.4, 146.4), (u + 2.4, 148.8), (u, 148.8)],
            0.004,
            0,
            0.204,
        )
    k.slab("Rust dark", APRON, [(468, 246), (546, 246), (552, 253), (460, 254)], 0.2, 0.02, 0.04)


PITS = {
    "gate": (APRON, [(112, 267), (266, 262), (264, 301), (95, 309)]),
    "exit": (APRON, [(447, 262), (560, 256), (590, 284), (447, 310)]),
    "near": (FLOOR, [(553, 382), (900, 352), (900, 470), (606, 446)]),
}


def deck(k):
    """Oiled plate around three open service pits."""
    rng = Random(35)
    k.group = "Upper deck"
    for outer, name in (
        ([(-320, 248), (290, 246), (290, 312), (-320, 312)], "gate"),
        ([(432, 246), (960, 246), (960, 312), (432, 312)], "exit"),
    ):
        k.frame("Dispatch deck", APRON, outer, PITS[name][1], 0.12)
    k.slab("Dispatch deck", APRON, [(290, 246), (432, 246), (432, 312), (290, 312)], 0.12)
    k.group = "Lower deck"
    k.slab("Dispatch deck", FLOOR, [(-320, 312), (500, 312), (500, 640), (-320, 640)], 0.12)
    k.frame("Dispatch deck", FLOOR, [(500, 312), (960, 312), (960, 640), (500, 640)], PITS["near"][1], 0.12)
    for _ in range(70):
        u, v = rng.uniform(-200, 820), rng.uniform(318, 470)
        w, h = rng.uniform(22, 80), rng.uniform(4, 16)
        if u + w > 505 and v + h > 350:
            continue
        quad = [(u, v), (u + w, v + 1), (u + w - 5, v + h), (u - 6, v + h - 1)]
        k.slab(rng.choice(("Deck umber", "Dispatch deck", "Deck soot")), FLOOR, quad, 0.01, 0, 0.003)
    for a, b in (
        ((74, 359), (182, 351)),
        ((64, 397.6), (182, 385)),
        ((506, 428), (580, 486)),
        ((536, 399), (610, 448)),
        ((590, 347), (780, 338)),
        ((-150, 408), (30, 406)),
        ((-100, 330), (178, 322)),
    ):
        score(k, "Oil black", FLOOR, add(a, (0, 1.2)), add(b, (0, 1.2)), 0.8, 0.005)
        score(k, "Deck edge", FLOOR, a, b, 0.55, 0.009)
    k.group = "Service pits"
    for (plane, pit), columns, rows, width in zip(PITS.values(), (11, 11, 8), (9, 10, 4), (0.13, 0.15, 0.17)):
        steel = "Mesh steel" if columns > 8 else None
        grille(k, "Mesh dark", plane, pit, columns, rows, width, 0.06, -0.03, steel)
        k.slab("Pit fire", plane, patch(pit, -0.25, -0.3, 1.25, 1.6), 0.05, 0, -0.75)
        throat = [plane.at(u, v, -0.02) for u, v in pit]
        base = [add(p, plane.normal, -0.75) for p in throat]
        ring = [[a, b, add(b, (0, 0.02, 0)), add(a, (0, 0.02, 0))] for a, b in zip(throat, base)]
        k.loft("Pit wall", ring, 0, True)
    for u0, u1, tone in ((178, 214, "Slate"), (196, 236, "Rust dark"), (486, 520, "Rust dark")):
        # Machinery below the grating blocks part of the glow.
        k.slab(tone, APRON, [(u0, 268), (u1, 268), (u1 + 8, 300), (u0 + 8, 300)], 0.2, 0.03, -0.42)
    k.group = "Pit rims"
    for plane, tone, quad in (
        (APRON, "Rust panel", [(100, 262), (274, 257.6), (272, 261.6), (106, 266.6)]),
        (APRON, "Rust panel", [(88, 310), (272, 302), (274, 306), (84, 315)]),
        (APRON, "Rust panel", [(440, 257), (560, 251.6), (566, 255), (440, 261)]),
        (APRON, "Rust panel", [(440, 311), (516, 299), (520, 304), (450, 316)]),
        (FLOOR, "Deck slab", [(508, 374), (900, 332), (900, 350), (552, 381)]),
        (FLOOR, "Deck slab", [(508, 374.6), (552, 382), (606, 446), (606, 470), (540, 400)]),
    ):
        k.slab(tone, plane, quad, 0.1, 0.012, 0.035)
    # Hazard paint survives in flakes around the openings.
    for plane, blot in (
        (APRON, [(116, 252), (138, 253), (137, 259), (122, 258), (112, 259)]),
        (APRON, [(78, 307), (94, 302), (92, 306), (82, 308)]),
        (APRON, [(120, 307), (146, 305), (144, 309), (120, 311)]),
        (APRON, [(76, 312), (110, 308.6), (110, 311.4), (84, 313)]),
        (APRON, [(180, 260.6), (216, 259.6), (216, 261.4), (182, 262.6)]),
        (APRON, [(464, 260), (500, 257), (502, 259.4), (466, 262)]),
        (FLOOR, [(509, 374), (530, 372.6), (553, 369), (549, 374), (534, 380), (524, 385)]),
        (FLOOR, [(550, 401), (556, 392), (566, 398), (578, 399), (577, 410), (562, 412)]),
        (FLOOR, [(600, 437), (601, 426), (607, 421), (622, 432), (634, 440), (624, 443), (604, 444)]),
        (FLOOR, [(596, 367), (612, 363), (628, 361), (624, 366), (606, 369)]),
        (FLOOR, [(572, 377), (590, 374), (584, 379), (574, 380)]),
        (FLOOR, [(660, 361), (700, 356), (690, 362), (664, 365)]),
        (FLOOR, [(92, 450), (100, 442), (114, 432), (112, 440), (102, 448)]),
        (FLOOR, [(68, 476), (74, 465), (93, 461), (88, 478), (76, 490)]),
    ):
        k.slab("Ochre worn", plane, ragged(blot, rng), 0.004, 0, 0.042)


def ramp(k):
    """The railed ramp down to the crew deck, with freight on the landing."""
    k.group = "Freight landing"
    k.slab("Rust dark", facing(6.45), [(-260, 372), (52, 362), (53, 382), (34, 402), (-260, 420)], 0.6, 0.03)
    landing = through((-100, 362, 6.4), (52, 361, 6.4), (30, 322, 8.6))
    k.slab("Deck umber", landing, [(-260, 372), (52, 362), (48, 322), (-260, 326)], 0.06, 0.01)
    for a, b in (
        (
            ((-90, 263, 8.4), (24, 271, 8.4), (24, 290, 8.4), (-90, 290, 8.4)),
            ((-80, 258, 9.4), (35, 262, 9.4), (36, 284, 9.4), (-80, 284, 9.4)),
        ),
        (
            ((-90, 296, 7.6), (34, 304, 7.6), (34, 356, 7.6), (-90, 366, 7.6)),
            ((-80, 287, 8.6), (42, 290, 8.6), (42, 340, 8.6), (-80, 346, 8.6)),
        ),
    ):
        crate(k, a, b, "Crate gold", "Slate worn")
        for t in (0.3, 0.62):
            # Pressed ribs run along the lids.
            ends = []
            for s in (0.05, 0.95):
                spot = blend(blend(a[0], a[1], s), blend(b[0], b[1], s), t)
                ends.append(add(point(*spot), (0, 0, 0.012)))
            k.beam("Slate worn", *ends, 0.16, 0.02, 0.006)
    k.group = "Landing rail"
    for path, r in (
        ([(-120, 293, 6.2), (48, 290, 6.6)], 0.032),
        ([(-120, 318, 6.2), (50, 313.4, 6.6)], 0.028),
        ([(-120, 340, 6.2), (51, 336, 6.6)], 0.028),
        ([(48, 290, 6.6), (50, 316, 6.6), (53, 362, 6.6)], 0.032),
        ([(48, 290, 6.6), (0, 322, 5.6), (-90, 384, 4.4)], 0.032),
        ([(50, 313, 6.6), (0, 352, 5.6), (-90, 424, 4.4)], 0.03),
        ([(51, 336, 6.6), (2, 380, 5.6), (-90, 462, 4.4)], 0.03),
        ([(0, 322, 5.6), (1, 352, 5.6), (4, 407, 5.6)], 0.034),
        ([(46, 361, 6.5), (4, 402, 5.7), (-60, 462, 4.6)], 0.045),
        ([(36, 361, 6.5), (4, 392, 5.8), (-60, 448, 4.6)], 0.03),
    ):
        rod(k, "Rail tan", path, r)
    k.group = "Ramp rail"
    for path, r in (
        ([(132, 314, 6.75), (134, 356, 6.55), (136.6, 395, 6.35)], 0.034),
        ([(78, 378, 4.9), (81, 430, 4.75), (85, 492, 4.6)], 0.036),
        ([(1, 464, 3.75), (6, 520, 3.7)], 0.04),
        ([(131.6, 315, 6.75), (78, 378, 4.9), (0, 464, 3.75), (-60, 530, 3.2)], 0.036),
        ([(133.6, 343, 6.6), (81, 410, 4.8), (28, 482, 3.9)], 0.032),
        ([(135, 370.6, 6.5), (83.6, 444, 4.72), (56, 490, 4.2)], 0.034),
    ):
        rod(k, "Rail tan", path, r)
    for spot in (
        (132, 316, 6.72),
        (133.6, 343, 6.58),
        (135, 370.6, 6.48),
        (78.6, 379, 4.86),
        (81, 411, 4.76),
        (83.6, 446, 4.68),
    ):
        k.ball("Rail tan", point(*spot), 0.052, 16)
    k.group = "Ramp"
    curbing = [(134, 396), (136.6, 401), (137, 420), (88, 484), (70, 520), (60, 520), (90, 472)]
    slope = through((135, 398, 6.2), (137, 420, 5.55), (80, 490, 4.2))
    k.slab("Deck soot", slope, curbing, 0.1, 0.012, 0.05)
    k.slab("Oil black", FLOOR, [(136, 396), (178, 388), (178, 420), (150, 420)], 0.01, 0, 0.012)
    well = [(137, 413), (150, 420), (164, 480), (170, 540), (60, 540), (92, 482)]
    k.slab("Oil black", FLOOR, well, 0.01, 0, 0.012)
    for i in range(6):
        # Treads catch a little light as they go down.
        a, b = blend((138, 413), (92, 478), i / 5.5), blend((149, 420), (164, 482), i / 5.5)
        k.slab("Deck umber", FLOOR, [a, b, add(b, (-1, 8)), add(a, (-4, 6))], 0.02, 0.006, 0.025)


def throat(k, plane, rear, mouth, glass, lift, tone="Bezel iron"):
    """Beveled cheeks lead from the bezel down to the glass."""
    a = [plane.at(u, v, lift) for u, v in mouth]
    b = [rear.at(u, v, 0.02) for u, v in patch(glass, -0.004, -0.004, 1.004, 1.004)]
    k.loft(tone, [[p, q, add(q, (0, 0.03, 0)), add(p, (0, 0.03, 0))] for p, q in zip(a, b)], 0, True)
    k.slab("Oil black", rear, patch(glass, -0.1, -0.1, 1.1, 1.1), 0.02, 0, -0.03)
    k.slab("Screen", rear, glass, 0.02, 0, 0.005)


def housing(k):
    """Two dark monitors in one armoured casting on the table."""
    k.group = "Monitor housing"
    front = through((282, 222, 6.0), (430, 220, 6.05), (274, 332, 5.72))
    shell = [(284, 220), (424, 216), (431, 221), (435, 330), (272, 333), (277, 262)]
    k.slab("Camo", front, shell, 0.9, 0.035)
    side = span(front.at(284, 220), front.at(272, 333), add(front.at(284, 220), (-0.16, 0.9, 0)))
    k.slab("Olive dark", side, [(284, 220), (270, 221), (263, 330), (272, 333), (277, 262)], 0.05, 0.02)
    crown = through((284, 220, 6.0), (424, 216, 6.05), (330, 213, 6.8))
    k.slab("Camo", crown, [(280, 222), (290, 214), (420, 211), (432, 219), (424, 220)], 0.06, 0.02, 0.03)
    k.slab("Rust bone", front, [(277, 283), (286, 283), (286, 307), (274, 307)], 0.04, 0.012, 0.04)
    k.slab("Slate worn", front, [(362, 222), (369, 221.6), (370, 230), (363, 230)], 0.03, 0.01, 0.03)
    for v in (238, 256, 274, 292, 312):
        rib = [(366.6, v), (370.4, v), (370.4, v + 14), (366.6, v + 14)]
        k.slab("Rust bone", front, rib, 0.03, 0.008, 0.03)
    for u, v, w, h in (
        (290, 222, 30, 6),
        (324, 222, 34, 5),
        (376, 220, 26, 6),
        (404, 220, 18, 6),
        (277, 236, 7, 40),
    ):
        k.slab("Camo", front, [(u, v), (u + w, v), (u + w, v + h), (u, v + h)], 0.03, 0.01, 0.018)
    rivets(k, "Gunmetal", front, (288, 224), (362, 222), 9, 0.012, 0.04)
    rivets(k, "Gunmetal", front, (374, 222), (426, 221), 7, 0.012, 0.04)
    for name, outer in (
        ("Map", [(288, 233), (364, 230), (365, 326), (286, 328)]),
        ("Network", [(371, 230), (428, 229), (425, 316), (370, 318)]),
    ):
        glass, mouth = SCREENS[name], patch(SCREENS[name], -0.07, -0.05, 1.07, 1.03)
        k.frame("Bezel iron", front, outer, mouth, 0.16, 0.012, 0.13)
        rim = patch(outer, -0.012, -0.01, 1.012, 1.01), patch(outer, 0.02, 0.015, 0.98, 0.985)
        k.frame("Raw bezel", front, *rim, 0.05, 0.008, 0.15)
        throat(k, front, front.shifted(0.035), mouth, glass, 0.13)
    # The chart display opens over a bright, scuffed sill.
    shelf = through((296, 317, 5.66), (358, 312.6, 5.7), (299, 309, 5.8))
    k.slab("Rust bone", shelf, [(296, 317), (358, 312.6), (353.4, 306.6), (299, 309.4)], 0.03, 0.008, 0.03)
    k.slab("Slate worn", shelf, [(320, 312), (338, 311), (339, 314), (320, 315)], 0.02, 0.006, 0.05)
    for u, v in ((292, 238), (292, 256), (292, 290), (360, 300), (293, 322), (360, 322), (361, 236)):
        k.ball("Gunmetal", front.at(u, v, 0.135), 0.018, 10)
    lip = [(378, 285), (420, 284), (422, 291), (414, 296), (386, 296.6), (376, 291)]
    k.slab("Bezel iron", front, lip, 0.05, 0.012, 0.17)
    tones = ("Key red", "Key green", "Key red", "Key red", None, "Key green", "Key green")
    levers(k, front.shifted(0.135), [(386, 297.6), (417, 296.4), (417, 307), (386, 308)], tones)
    k.slab("Oil black", front, [(388, 314), (412, 313), (406, 325), (394, 326)], 0.05, 0.012, 0.15)
    k.slab("Slate worn", front, [(415, 286), (421, 285), (421, 289), (416, 290)], 0.03, 0.01, 0.19)

    k.group = "Query box"
    box = through((293, 168, 6.15), (375, 168, 6.2), (293, 206, 6.12))
    shell = [
        (292, 170),
        (298, 163.4),
        (365, 163),
        (375, 170),
        (375, 206),
        (331, 208),
        (329, 206.4),
        (293, 206),
    ]
    k.slab("Camo dark", box, shell, 0.55, 0.03)
    k.slab("Olive dark", box, [(333, 170), (373, 170), (373, 205), (333, 205)], 0.03, 0.012, 0.02)
    k.slab("Rust bone", box, [(334, 201), (374, 200), (374, 206), (334, 207)], 0.05, 0.012, 0.04)
    k.slab("Olive dark", box, [(294, 170), (297.6, 170), (297.6, 206), (294, 206)], 0.05, 0.012, 0.05)
    cabinet(k, box.shifted(0.04), SCREENS["News"], (0.1, 0.1), 0.2, "Bezel iron", "Gunmetal", 0.05)
    levers(k, box, [(337, 177), (370, 176), (370, 198), (338, 199)], ("Rust brown",) * 4, "Raw steel", 0.05)
    for i in range(4):
        u = 337.6 + i * 8.6
        k.slab(
            "Key white",
            box,
            [(u, 187), (u + 5.4, 186.8), (u + 5.8, 198), (u + 0.5, 198.4)],
            0.07,
            0.012,
            0.09,
        )
    k.slab("Slate worn", box, [(308, 207), (336, 207), (336, 216), (308, 216)], 0.4, 0.02, -0.1)
    k.slab("Oil black", box, [(294, 206), (366, 208), (368, 216), (288, 216)], 0.4, 0.02, -0.2)
    k.slab("Rust bone", front, [(309, 214), (334, 213.6), (334, 218), (309, 219)], 0.3, 0.02, 0.05)

    k.group = "Trackball tower"
    tower = through((434, 258, 6.3), (450, 258, 6.4), (434, 320, 6.2))
    shell = [(430, 262), (435, 256.6), (446, 256), (451, 262), (450, 326), (430, 326)]
    k.slab("Camo dark", tower, shell, 0.7, 0.03)
    slot = [(434, 262), (437, 260), (445, 260), (447.6, 263), (447, 276), (434, 276)]
    k.slab("Oil black", tower, slot, 0.02, 0.006, 0.012)
    k.ball("Polished", tower.at(440.6, 268, 0.02), 0.075, 28)
    for v, tone in ((282.4, "Key red"), (286.8, "Key green"), (291.4, "Key red")):
        k.slab(tone, tower, [(435, v), (448, v - 0.2), (448, v + 2.6), (435, v + 2.8)], 0.03, 0.006, 0.03)


def panel(k, rng, plane, outline, columns, rows, fill=0.6):
    """Mottled armour with small proud sheets."""
    k.slab("Camo", plane, outline, 0.3, 0.025)
    field = patch(outline, 0.03, 0.03, 0.97, 0.97)
    plates(k, rng, plane, field, columns, rows, ("Camo", "Camo", "Camo grey"), 0.006, fill, 0.02)


def post(k, plane, a, b, lift=0.05):
    """A pale upright edge strip with a dark joint beside it."""
    k.slab("Trim bone", plane, [a, add(a, (1.4, 0)), add(b, (1.4, 0)), b], 0.03, 0.004, lift)
    k.slab(
        "Oil black",
        plane,
        [add(a, (1.4, 0)), add(a, (2.6, 0)), add(b, (2.6, 0)), add(b, (1.4, 0))],
        0.01,
        0,
        lift - 0.01,
    )


def console(k):
    """A wedge-shaped command table painted in worn camouflage."""
    rng = Random(27)
    k.group = "Table top"
    top = [(186, 362), (213, 331), (254, 325), (420, 324), (444, 319), (480, 341)]
    top += [(428, 348), (393, 362), (312, 369), (294, 341), (284, 360)]
    k.slab("Camo", TABLE, top, 0.2, 0.02)
    k.slab("Slate paint", TABLE, [(194, 364), (216, 349), (292, 342.6), (283, 359.4)], 0.02, 0.008, 0.015)
    paint = [(388, 337), (452, 330.6), (476, 341), (428, 346), (408, 351), (400, 344)]
    k.slab("Slate paint", TABLE, paint, 0.02, 0.008, 0.015)
    for quad in (
        [(236, 353), (247, 355), (246, 360), (238, 361)],
        [(262, 345), (270, 344), (266, 351), (260, 352)],
        [(249, 351), (257, 353), (254, 356), (248, 354)],
        [(220, 357), (225, 356), (224, 360), (218, 361)],
        [(424, 332), (433, 333), (431, 339), (423, 336)],
        [(404, 338), (411, 338), (410, 341), (404, 341)],
        [(456, 335), (468, 337), (470, 341), (460, 339)],
    ):
        k.slab("Ochre worn", TABLE, ragged(quad, rng, 4, 0.8), 0.003, 0, 0.02)
    for _ in range(9):
        u, v = rng.uniform(300, 390), rng.uniform(334, 350)
        k.slab("Camo", TABLE, [(u, v), (u + 22, v - 1), (u + 24, v + 6), (u + 2, v + 8)], 0.02, 0.005, 0.012)

    k.group = "Port pedestal"
    port = through((193, 366, 4.46), (283, 360, 4.64), (169, 470, 4.36))
    panel(k, rng, port, [(193, 366), (283, 360), (271, 457), (169, 470)], 4, 3, 0.4)
    k.slab("Oil black", facing(4.8), [(187, 356), (196, 366), (176, 470), (163, 472), (168, 400)], 0.05)
    # The far side of the pedestal falls away into shadow.
    a, b = port.at(283, 360), port.at(271, 457)
    cheek = [a, b, add(b, (0.05, 0.9, 0)), add(a, (0.0, 0.7, 0))]
    k.loft("Camo dark", [cheek, [add(p, (-0.05, 0, 0)) for p in cheek]])
    slot = [(240, 366.6), (259.4, 365.6), (263, 453), (259.4, 452), (256.6, 371), (240, 372)]
    k.slab("Oil black", port, slot, 0.02, 0.004, 0.034)
    k.slab("Camo grey", port, [(242, 374), (255.6, 372.6), (258, 408), (243, 410)], 0.03, 0.01, 0.04)
    k.slab("Camo grey", port, [(243, 414), (258.6, 412.6), (260, 451), (246, 453)], 0.03, 0.01, 0.04)
    for path in (
        [(193, 366), (224, 364)],
        [(182, 418), (224, 413), (240, 411)],
        [(262, 409.6), (277, 408)],
        [(170, 468.6), (228, 461), (271, 456)],
    ):
        bead(k, "Trim bone", port, path, 1.3, 0.05)
    for a, b in (((192, 367), (170, 468)), ((224, 365), (227.6, 461)), ((282, 361), (270.6, 456))):
        post(k, port, a, b)
    for i in range(4):
        v = 418 + i * 5
        k.slab("Oil black", port, [(265, v), (272, v - 0.6), (272, v + 1.4), (265, v + 2)], 0.02, 0.004, 0.04)
    k.group = "Exit badge"
    badge = [(195.6, 372), (219.6, 369.6), (220, 391.6), (197, 394.6)]
    k.frame("Badge rim", port, badge, patch(badge, 0.1, 0.11, 0.9, 0.89), 0.05, 0.006, 0.08)
    k.slab("Badge plate", port, patch(badge, 0.05, 0.05, 0.95, 0.95), 0.04, 0, 0.05)
    mark = patch(badge, 0.24, 0.26, 0.76, 0.74)
    for i in (0, 1):
        # Two crossed bars make the mark.
        score(k, "Badge cross", port, mark[i], mark[i + 2], 2.3, 0.064 + 0.003 * i, 0.012)

    k.group = "Centre pedestal"
    desk = through((312, 368, 4.42), (390, 361, 4.5), (306, 398, 4.08))
    k.slab("Slate paint", desk, [(311, 368), (390, 361), (407, 391), (306, 398.6)], 0.14, 0.02)
    k.slab("Oil black", desk, [(318, 371), (386, 364.6), (400, 388.6), (320, 395)], 0.02, 0, 0.004)
    tones = ("Key slate", "Key slate", "Key slate", "Key grey")
    field = [(320, 372.6), (384, 366.4), (396.6, 387), (322.6, 393.4)]
    keyboard(k, rng, desk, field, 17, 5, tones, "Oil black", 0.02)
    for quad in (
        [(312, 383), (317, 381), (318, 388), (313, 391)],
        [(344, 394), (358, 392.4), (360, 394), (350, 396)],
        [(388, 372), (394, 380), (393, 384), (388, 377)],
    ):
        k.slab("Ochre worn", desk, ragged(quad, rng, 4, 0.7), 0.003, 0, 0.004)
    flank = through((293, 342, 5.0), (312, 368, 4.42), (306, 398, 4.08))
    k.slab("Slate paint", flank, [(293, 341), (312, 368), (306, 399), (283, 361)], 0.05, 0.012)
    k.slab("Oil black", facing(4.62), [(283, 358), (308, 392), (304, 520), (262, 520), (271, 457)], 0.05)
    front = through((306, 398, 4.08), (407, 391, 4.14), (300, 500, 3.94))
    for quad in (
        [(306, 398), (366, 394), (366, 512), (298, 520)],
        [(366, 394), (407, 391), (407, 407), (366, 409.6)],
        [(366, 474), (407, 469), (414, 506), (366, 512)],
        [(407, 391), (420, 394), (442, 506), (414, 506)],
    ):
        k.slab("Camo", front, quad, 0.12, 0.012)
    k.slab("Camo", front, [(420, 394), (447, 386), (474, 500), (442, 506)], 0.1, 0.02, -0.02)
    for quad in (
        [(310, 402), (362, 398), (361, 446), (307, 452)],
        [(306, 460), (361, 454), (361, 506), (302, 514)],
    ):
        plates(k, rng, front, quad, 2, 1, ("Camo", "Camo grey"), 0.02, 1.0)
    bracket = [(360, 401), (377, 399.4), (377, 406), (366, 408), (366, 446), (361, 446)]
    k.slab("Camo grey", front, bracket, 0.04, 0.012, 0.03)
    for path in (
        [(306, 398.6), (342, 395.6)],
        [(305, 457), (368, 448)],
        [(410, 443), (427, 440)],
        [(427, 440), (456, 435.6)],
    ):
        bead(k, "Trim bone", front, path, 1.5, 0.05)
    for a, b in (
        ((338.4, 399), (335, 512)),
        ((405, 402), (430, 506)),
        ((420, 396), (443, 506)),
        ((445, 387), (471, 500)),
    ):
        post(k, front, a, b)
    k.group = "Service tube"
    # One small green tube glows inside the open bay below the keyboard.
    rear, inset = front.shifted(-0.3), front.shifted(-0.06)
    k.slab("Oil black", rear, [(352, 398), (420, 396), (420, 482), (352, 486)], 0.02)
    k.slab("Tube green", rear, [(374, 414), (392, 412.6), (392, 438), (374, 440)], 0.03, 0.01, 0.03)
    tray = through((370, 447, 4.05), (397, 444, 4.1), (374, 440, 4.3))
    k.slab("Raw steel", tray, [(370, 447.6), (397, 445), (391.6, 438), (373.6, 440)], 0.03, 0.008)
    k.slab("Bezel iron", inset, [(366, 449), (401, 446), (402, 470), (366, 474)], 0.04, 0.01)
    for j in range(6):
        for i in range(9):
            u, v = 369 + i * 3.6, 452 + j * 3.3 - i * 0.32
            hole = [(u, v), (u + 1.8, v), (u + 1.8, v + 1.6), (u, v + 1.6)]
            k.slab("Oil black", inset, hole, 0.01, 0, 0.004)
    for v in (428, 446, 462):
        k.slab(
            "Slate worn", inset, [(402, v), (406, v - 0.4), (406, v + 7), (402, v + 7.4)], 0.05, 0.01, 0.01
        )

    k.group = "Starboard pedestal"
    star = through((440, 346, 5.1), (478, 342, 5.25), (456, 434, 4.96))
    panel(k, rng, star, [(441, 346), (478, 342), (508, 427), (456, 434)], 2, 2, 0.4)
    inner = through((418, 349, 5.0), (441, 346, 5.1), (455, 434, 4.96))
    k.slab("Camo", inner, [(414, 348), (442, 345.6), (457, 434), (446, 436), (424, 392)], 0.2, 0.02)
    k.slab("Oil black", inner, [(430, 349.6), (439, 348.8), (441, 353.6), (432, 354.4)], 0.02, 0, 0.01)
    k.slab("Oil black", star, [(440, 349), (442.4, 348.8), (446, 384), (443.6, 384)], 0.02, 0, 0.03)
    for path in ([(418, 348.6), (478, 341.6)], [(447, 388), (492, 384)], [(456, 433.6), (507, 427)]):
        bead(k, "Trim bone", star, path, 1.4, 0.05)
    for a, b in (((476, 342), (505.6, 427)), ((444, 386), (455.4, 433))):
        post(k, star, a, b)
    cover = [(457.6, 396), (479, 393.4), (483, 426), (461, 429)]
    k.frame("Trim bone", star, cover, shrink(cover, 0.7), 0.03, 0.003, 0.03)
    for u, v in ((471, 398), (471.6, 405), (472.4, 412), (461, 368)):
        k.slab(
            "Camo grey",
            star,
            [(u, v), (u + 6, v - 0.6), (u + 6.6, v + 4), (u + 0.6, v + 4.6)],
            0.04,
            0.01,
            0.035,
        )
    k.slab("Oil black", facing(5.6), [(440, 380), (508, 420), (498, 436), (456, 444), (440, 440)], 0.3)

    k.group = "Hand control"
    # The grip sweeps down to three lit keys.
    rows = []
    for u0, v0, u1, v1, d, h in (
        (388, 356, 408, 352, 4.78, 0.02),
        (393, 361, 414, 357, 4.62, 0.1),
        (400, 369, 422, 366, 4.46, 0.1),
        (408, 378, 431, 375, 4.32, 0.06),
        (411, 390, 434, 387, 4.24, 0.02),
    ):
        a, b = point(u0, v0, d), point(u1, v1, d)
        crown = [add(blend(a, b, i / 8), (0, 0, h * sin(pi * i / 8))) for i in range(9)]
        rows.append([*crown, add(b, (0, 0, -0.16)), add(a, (0, 0, -0.16))])
    k.loft("Bezel iron", rows, 0.008)
    pad = through((409, 377, 4.26), (430, 374.6, 4.27), (411, 388, 4.2))
    k.slab("Rust bone", pad, [(408, 375), (430.6, 373), (433, 388), (410.6, 390)], 0.05, 0.012, 0.02)
    k.slab("Oil black", pad, [(411, 377), (429, 375.4), (430.4, 386), (412.6, 387.6)], 0.02, 0.004, 0.03)
    for i, tone in enumerate(("Pip red dim", "Key lime", "Pip red dim")):
        u = 412.6 + i * 5.8
        cap = [(u, 379.4), (u + 4.4, 379), (u + 4.8, 385), (u + 0.6, 385.4)]
        k.slab(tone, pad, cap, 0.02, 0.005, 0.045)
    k.group = "Table buttress"
    column = facing(5.6)
    shell = [(178, 300), (180, 286), (186, 281), (193, 281), (200, 288), (205, 302)]
    shell += [(207, 332), (214, 340), (198, 352), (184, 372), (178, 372)]
    k.slab("Camo", column, shell, 0.34, 0.07)
    k.slab("Oil black", column, [(179, 299), (190.6, 298.4), (191.6, 336), (180, 337)], 0.02, 0.006, 0.006)
    k.slab("Camo", column, [(181, 301), (189, 300.6), (189.6, 334), (182, 334.6)], 0.03, 0.02, 0.02)
    k.slab("Slate paint", TABLE, [(191, 354), (214, 339), (217, 345), (196, 362)], 0.05, 0.01, 0.05)


def exchange(k):
    """A recessed desk with its trade terminal and two keyboards."""
    rng = Random(19)
    k.group = "Trade niche"
    back = NICHE.shifted(-0.9)
    k.slab("Rust panel", back, [(550, 146), (860, 134), (860, 300), (550, 270)], 0.1)
    opening = [(554, 147), (820, 140), (820, 262), (555, 250)]
    k.frame("Outpost trim", NICHE, [(549, 141), (860, 130), (860, 330), (549, 296)], opening, 0.9, 0.03, 0.02)
    k.slab("Oil black", NICHE, [(552, 146), (820, 139), (820, 151), (552, 152)], 0.3, 0.02, -0.12)
    k.slab("Oil black", back, [(552, 150), (572, 150), (568, 236), (560, 256), (552, 250)], 0.1, 0, 0.05)
    slope = through((573, 152, 12.0), (640, 151, 10.6), (570, 176, 11.8))
    k.slab("Outpost panel", slope, [(572, 152), (820, 148), (820, 178), (570, 176)], 0.1, 0.02)
    for u in (584, 604, 624, 650, 690):
        k.slab("Oil black", slope, [(u, 153), (u + 0.7, 153), (u + 0.9, 174), (u + 0.1, 174)], 0.01, 0, 0.006)
        k.ball("Trim bone", slope.at(u + 9, 160, 0.03), 0.045, 14)
    screen = through((570, 176, 11.8), (638, 178, 10.4), (568, 230, 11.7))
    k.slab("Outpost panel", screen, [(568, 176), (820, 182), (820, 268), (564, 252)], 0.2, 0.02, -0.05)
    k.group = "Trade terminal"
    glass, mouth = SCREENS["Contracts"], patch(SCREENS["Contracts"], -0.06, -0.05, 1.06, 1.05)
    outer = [(571, 176), (637, 178.6), (634, 236), (568, 229)]
    k.frame("Bezel iron", screen, outer, mouth, 0.2, 0.025, 0.14)
    throat(k, screen, screen.shifted(-0.01), mouth, glass, 0.14)
    for quad in (
        [(573, 178), (584, 178.4), (584, 180), (573, 179.6)],
        [(633, 190), (635.6, 190.2), (635, 200), (632.6, 199.8)],
        [(576, 226), (590, 227.6), (590, 229.4), (576, 227.8)],
        [(606, 230), (622, 231.6), (622, 233.6), (606, 232)],
    ):
        k.slab("Raw bezel", screen, quad, 0.03, 0.008, 0.165)
    red, green = "Key red", "Key green"
    for quad, tones in (
        ([(572, 235), (591, 236.6), (591, 243), (572, 241.4)], (green, red, red, green, None, red, green)),
        ([(612, 238.6), (633, 240.6), (633, 247), (612, 245)], (green, red, green, green, None, red, green)),
        ([(656, 243), (690, 246), (690, 253), (656, 250)], (green, red, green, None, red, red, green)),
    ):
        levers(k, screen, quad, tones, "Rust bone", 0.05)
    k.group = "Trade desk"
    shelf = through((573, 250, 11.4), (632, 256, 10.2), (570, 269, 10.5))
    k.slab("Shelf tan", shelf, [(574, 249), (820, 266), (820, 296), (640, 280), (566, 270)], 0.12, 0.02)
    k.slab("Oil black", shelf, [(630.6, 255), (632, 255), (627, 279), (625.4, 279)], 0.01, 0, 0.006)
    for quad in (
        [(577.4, 254), (596.4, 255.8), (592.6, 268.6), (574, 266.4)],
        [(608, 257.4), (628, 259.4), (623, 273), (603.6, 270.6)],
        [(656, 262), (690, 265), (688, 280), (652, 276)],
    ):
        keyboard(k, rng, shelf, quad, 9, 5, ("Key slate", "Key slate", "Key grey"), "Oil black", 0.03)
    pod = [(556, 257), (563, 249), (573, 248), (576, 251), (572, 267), (568, 270), (558, 268)]
    k.slab("Shelf tan", shelf, pod, 0.2, 0.03, 0.1)
    k.slab("Oil black", shelf, shrink(pod, 1.6), 0.03, 0.01, 0.11)
    k.ball("Polished", shelf.at(567, 256.6, 0.14), 0.085, 24)
    for v in (261.6, 264.6):
        k.slab(
            "Key red", shelf, [(560, v), (569, v + 0.8), (569, v + 2.2), (560, v + 1.4)], 0.02, 0.005, 0.13
        )
    front = through((566, 270, 10.5), (640, 280, 9.3), (566, 312, 10.9))
    k.slab("Outpost wall", front, [(556, 268), (640, 280), (820, 300), (820, 372), (556, 316)], 0.2, 0.03)
    bead(k, "Trim bone", front, [(566, 288), (640, 300), (820, 326)], 1.2, 0.04)
    field = [(566, 292), (820, 330), (820, 366), (566, 312)]
    plates(k, rng, front, field, 6, 1, ("Outpost wall", "Olive dark"), 0.02, 0.8)
    k.slab("Oil black", facing(10.2), [(560, 296), (572, 299), (602, 322), (560, 322)], 0.2)


def chair(k):
    """A high-backed seat turned toward the terminal."""
    k.group = "Seat"
    shell = []
    for v, u0, u1, d in (
        (290, 511, 566, 9.55),
        (278, 510.4, 563, 9.6),
        (262, 510, 560, 9.65),
        (248, 511, 556, 9.7),
        (238, 514, 551.6, 9.75),
        (230, 518, 544.6, 9.8),
    ):
        # Each section bows toward the lens and has a flat rear.
        a, b = point(u0, v, d), point(u1, v, d - 0.1)
        arc = [add(blend(a, b, i / 8), (0, -0.27 * sin(pi * i / 8), 0)) for i in range(9)]
        shell.append([*arc, add(b, (0, 0.24, 0)), add(blend(a, b, 0.5), (0, 0.3, 0)), add(a, (0, 0.2, 0))])
    k.loft("Seat grey", shell, 0.02)
    left = [point(u, v, 9.32) for u, v in ((526, 288), (526.6, 268), (530, 250), (535, 233))]
    right = [point(u, v, 9.3) for u, v in ((533, 290), (535, 270), (538.6, 250), (544.4, 233))]
    k.skin("Seat pad", left, right, (0, 0.1, 0), 0.02)
    wing = [(511, 246), (518, 230), (533, 231), (527, 252), (526, 288), (511, 288)]
    k.slab("Seat dark", facing(9.32), wing, 0.08, 0.02)
    rest = [
        (516, 226),
        (518, 213),
        (525, 208.6),
        (533, 209),
        (528, 218),
        (525.6, 228),
        (534, 231),
        (518, 232),
    ]
    k.slab("Seat dark", facing(9.7), rest, 0.3, 0.05)
    rest = [
        (526, 222),
        (531, 211),
        (536, 209),
        (542, 213.6),
        (543.6, 220),
        (542, 229),
        (536, 231),
        (526, 228),
    ]
    k.slab("Seat grey", facing(9.58), rest, 0.26, 0.06)
    pan = through((526, 290, 9.5), (588, 294, 8.9), (566, 286, 10.0))
    base = [(522, 289), (540, 284), (562, 284), (566, 288), (586, 288), (589.6, 292), (587, 299), (560, 301)]
    k.slab("Seat grey", pan, [*base, (538, 298)], 0.14, 0.05, 0.05)
    k.group = "Seat springs"
    for path in (
        [(520.6, 288, 9.5), (521, 308, 9.45), (521.6, 326, 9.4)],
        [(546, 296, 9.5), (540, 308, 9.4), (532, 324, 9.3)],
        [(564, 299, 9.5), (571, 311, 9.4), (577, 324, 9.3)],
        [(551, 296, 9.9), (549, 312, 9.95), (548, 322, 10.0)],
    ):
        line = curve(path, 14)
        rod(k, "Seat spring", line, 0.05, 12, 0.35)
        rod(k, "Seat dark", [line[-1], add(line[-1], (0.6, 4, -0.02))], 0.08, 12)
    x, y, _ = point(549, 330, 9.6)
    k.drum("Seat dark", (x, y, 0.05), 0.55, 0.08, bevel=0.02, count=40)


def pilots(k):
    """The wall station beside the ramp."""
    rng = Random(2)
    k.group = "Pilot station"
    wall = through((8, 146, 12.9), (62, 146, 13.4), (8, 226, 12.6))
    shell = [(8, 154), (14, 147), (46, 146), (58, 156), (70, 176), (71, 262), (6, 266)]
    k.slab("Shelf dark", wall, shell, 0.9, 0.03)
    k.slab("Oil black", wall, [(-120, 150), (6, 150), (6, 266), (-120, 280)], 0.5, 0.02, -0.2)
    k.slab("Olive light", wall, [(12, 146), (48, 145), (52, 156), (8, 157)], 0.3, 0.03, 0.12)
    cabinet(k, wall.shifted(0.12), SCREENS["Pilot"], (0.16, 0.16), 0.3, "Bezel iron", "Gunmetal", 0.07)
    tones = ("Key red", "Key red", None, "Key green")
    levers(k, wall, [(36, 197), (47, 196.6), (47, 202), (36, 202.4)], tones, "Rust bone", 0.05)
    k.group = "Pilot shelf"
    shelf = through((13, 210, 12.0), (56, 204, 12.4), (9, 225, 11.2))
    k.slab("Shelf tan", shelf, [(12.4, 209), (36, 207), (43, 219.4), (9, 225)], 0.12, 0.02)
    k.slab("Shelf tan", shelf, [(37, 206.4), (55, 205), (71, 217.6), (56, 219), (45, 219.6)], 0.12, 0.02)
    k.slab("Oil black", shelf, [(18.6, 210.4), (28.4, 209.4), (33.4, 219), (23, 220.6)], 0.04, 0.008, 0.02)
    k.slab("Bezel olive", shelf, [(20.6, 212), (27.6, 211.2), (31.4, 217.8), (24, 219)], 0.02, 0.004, 0.026)
    field = [(39.4, 208.4), (50, 207.4), (53.4, 215.4), (43.4, 217)]
    keyboard(k, rng, shelf, field, 5, 4, ("Key slate", "Key slate", "Key grey"), "Oil black", 0.03)
    chest = through((9, 226, 11.2), (71, 218, 11.8), (11, 262, 11.4))
    k.slab("Shelf dark", chest, [(9, 226), (44, 220.6), (46, 261), (12, 265)], 0.5, 0.025)
    k.slab("Shelf dark", chest, [(45, 221), (56, 220), (57, 260), (47, 261)], 0.5, 0.02, -0.08)
    k.slab("Shelf dark", chest, [(56, 220), (71, 218), (72, 257), (58, 260)], 0.5, 0.025)
    for path in (
        [(10, 235), (44, 230)],
        [(12, 250), (44.6, 245)],
        [(57, 228.6), (72, 226)],
        [(58, 242.6), (72.4, 240)],
    ):
        bead(k, "Trim bone", chest, path, 1.0, 0.04)


def freight(k):
    """One battered case sits at the lens."""
    k.group = "Near freight"
    top = through((568, 444, 2.75), (640, 433, 3.05), (612, 482, 2.3))
    k.slab("Case white", top, rounded([(567, 444), (730, 420), (840, 520), (640, 536)], 0.05, 4), 0.16, 0.03)
    k.slab("Case gold", top, [(582, 446), (720, 424), (800, 500), (640, 512)], 0.01, 0.002, 0.006)
    for quad in (
        [(588, 449), (598, 446.6), (601, 449), (592, 451.6)],
        [(593, 452), (606, 453), (605, 456), (597, 456)],
        [(608, 451), (618, 449.6), (620, 452), (610, 454)],
        [(626, 446), (652, 441), (653, 442.4), (627, 447.4)],
        [(628, 449), (656, 444), (657, 445.4), (629, 450.4)],
        [(631, 452), (660, 447), (661, 448.4), (632, 453.4)],
    ):
        k.slab("Case print", top, quad, 0.002, 0, 0.008)
    slot = rounded([(606, 464), (700, 446), (706, 452), (612, 469)], 0.2)
    k.slab("Oil black", top, slot, 0.03, 0.004, 0.012)
    side = [add(top.at(u, v, -0.17), (0, 0.03, 0)) for u, v in ((567, 444), (640, 536))]
    k.skin("Case white", side, [add(p, (0, 0, -0.7)) for p in side], (0.1, 0.05, 0), 0.01)
    high, low = ([add(p, (-0.015, -0.01, drop)) for p in side] for drop in (-0.09, -0.5))
    k.skin("Case gold", high, low, (0.05, 0.02, 0), 0.006)


def dispatch():
    kit = Set()
    for part in (roof, hull, gate, cargo, deck, ramp, housing, console, exchange, chair, pilots, freight):
        part(kit)
    heavens(kit, 112, (-150, 40, 800, 112), 900)
    return kit

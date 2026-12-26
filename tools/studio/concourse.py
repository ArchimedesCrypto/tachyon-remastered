"""Alpha starbase control room. An original metre-scale set for a fixed camera.

The room keeps the layout that players know: a weathered star-shaped bulkhead,
two triangular ports, an exit alcove, a hazed hangar passage and three heavy
consoles. Every part is modeled here and no retail artwork is used.
"""

from math import cos, sin, tau
from random import Random

from .sightline import (
    EYE,
    FLOOR,
    FOCAL,
    HORIZON,
    Plane,
    Set,
    add,
    blend,
    curve,
    facing,
    inside,
    patch,
    point,
    shrink,
    through,
    upright,
)

__all__ = ["EYE", "FOCAL", "HORIZON", "SCREENS", "alpha", "cabinet", "point"]

# Corners of the live glass, clockwise from the top left, in the 640 by 480
# station layout. The mean of each set is the center of a native region.
# tools/glide/rooms.cpp draws onto the same corners.
SCREENS = {
    "Station": ((20, -4), (153, 43), (129, 88), (-10, 53)),
    "Fuel": ((390, 84), (453, 71), (468, 110), (405, 119)),
    "Link": ((553, 51), (629, 37), (641, 84), (565, 96)),
    "Options": ((13, 208), (50, 210), (52, 248), (13, 246)),
    "News": ((72, 207), (106, 208), (113, 245), (73, 244)),
    "Board": ((489, 336), (537, 340), (527, 381), (479, 375)),
    "File": ((571, 345), (629, 349), (625, 393), (567, 389)),
    "Scope": ((203, 299), (233, 302), (227, 327), (197, 324)),
    "Signal": ((285, 299), (326, 295), (326, 327), (279, 335)),
}

DECK = Plane((0, 0, 0.45), (0, 0, 1))
LEFT = through((0, 100, 11.5), (250, 100, 13), (250, 250, 13))
RIGHT = through((390, 120, 13), (640, 120, 11.2), (390, 250, 13))
KITE = facing(12.85)
KIOSK = through((0, 188, 11.35), (143, 287, 11.8), (0, 296, 11.25))
RISER = facing(11.6)
FACE = through((485, 337, 3.38), (629, 409, 3.1), (465, 385, 3.16))
PORT = through((140, 382, 6.72), (247, 400, 6.1), (256, 291, 6.35))
STARBOARD = through((247, 400, 6.1), (405, 365, 7.44), (256, 291, 6.35))
STILL = (0, 0, 0)


def cabinet(k, plane, quad, rim=(0.09, 0.1), deep=0.3, shell="Charred", trim="Gunmetal", lip=0.045):
    """Recess a display in a folded steel hood."""
    s, t = rim
    outer = patch(quad, -s, -t, 1 + s, 1 + t)
    ledge = patch(quad, -s * 0.42, -t * 0.42, 1 + s * 0.42, 1 + t * 0.42)
    k.frame(shell, plane, outer, ledge, lip + 0.02, 0.012, lip)
    k.frame("Soot", plane, ledge, patch(quad, 0.012, 0.012, 0.988, 0.988), 0.03, 0.004, lip * 0.45)
    k.slab("Screen", plane, quad, 0.02)
    body = patch(quad, -s * 0.92, -t * 0.92, 1 + s * 0.92, 1 + t * 0.92)
    front = [plane.at(u, v, -0.022) for u, v in body]
    middle = add(blend(front[0], front[2], 0.5), plane.normal, -deep)
    k.loft(
        shell,
        [
            front,
            [add(p, plane.normal, -deep * 0.45) for p in front],
            [blend(add(p, plane.normal, -deep), middle, 0.22) for p in front],
        ],
        0.015,
    )
    for i in (0, 1):
        for j in (0, 1):
            at = inside(outer, 0.03 + 0.94 * i, 0.04 + 0.92 * j)
            k.ball(trim, plane.at(*at, lip), 0.011, 8)


def lamps(k, plane, quad, lift=0.16, finish="Tube", cells=((0.07, 0.24), (0.29, 0.71), (0.76, 0.93))):
    """A caged worklight with separate lenses."""
    k.slab("Gunmetal", plane, patch(quad, -0.05, -0.12, 1.05, 1.12), lift * 0.7, 0.05, lift * 0.62)
    k.slab("Charred", plane, quad, lift * 0.4, 0.03, lift * 0.82)
    for a, b in cells:
        k.slab(finish, plane, patch(quad, a, 0.2, b, 0.78), 0.02, 0.008, lift)


def rivets(k, finish, plane, a, b, count, radius=0.018, lift=0.0):
    for i in range(count):
        k.ball(finish, plane.at(*blend(a, b, i / max(1, count - 1)), lift), radius, 8)


def louvres(k, plane, quad, rows, finish="Plate", gap=0.22, lift=0.05):
    k.slab("Soot", plane, quad, 0.05, 0, lift * 0.2)
    for i in range(rows):
        k.slab(
            finish, plane, patch(quad, 0.015, (i + gap) / rows, 0.985, (i + 0.98) / rows), 0.05, 0.009, lift
        )


def switches(k, rng, plane, quad, columns, rows, lift=0.02, fill=0.72, size=(0.5, 0.42)):
    """Scatter small indicator caps over a dark instrument board."""
    tones = ("Pip", "Pip", "Pip", "Pip amber", "Pip amber", "Pip red", "Gunmetal", "Gunmetal")
    for j in range(rows):
        for i in range(columns):
            if rng.random() > fill:
                continue
            s, t = (i + rng.uniform(0.1, 0.4)) / columns, (j + rng.uniform(0.15, 0.5)) / rows
            cap = patch(quad, s, t, s + size[0] / columns, t + size[1] / rows)
            k.slab(rng.choice(tones), plane, cap, 0.012, 0, lift)


def bulkhead(k):
    """The star frame. Two curved arms meet at a ported central pillar."""
    left_arch = [(-6, 87), (60, 99.5), (120, 112), (165, 121), (188, 128)]
    left_arch += [(208, 142), (224, 161), (236, 188), (245, 220), (253, 250)]
    right_arch = [(644, 91), (600, 98), (560, 104), (500, 113), (450, 120), (420, 126)]
    right_arch += [(395, 141), (377, 160), (364, 187), (355, 215), (347, 243)]
    for name, plane, sill, hole, arch, spine in (
        (
            "Port arm",
            LEFT,
            [(-6, 62), (100, 67), (150, 72), (180, 78), (205, 73), (230, 55), (248, 28), (258, -6)],
            [(-6, 48), (100, 57), (148, 59), (172, 59), (194, 55), (213, 45), (229, 25), (240, -6)],
            left_arch,
            [(262, 284), (283, 284), (284, 262), (287, 206), (242, 116), (241.4, 109), (292, 10), (296, -6)],
        ),
        (
            "Starboard arm",
            RIGHT,
            [(644, 52), (560, 66), (480, 76), (410, 78), (386, 68), (366, 46), (352, 20), (345, -6)],
            [(644, 40), (560, 54), (480, 64), (420, 64), (401, 53), (386, 36), (375, 16), (369, -6)],
            right_arch,
            [(340, 284), (323, 284), (322, 262), (319, 206), (370.6, 117), (369, 109), (328, 10), (326, -6)],
        ),
    ):
        k.group = name
        a, b = curve(hole, 5), curve(sill, 5)
        k.slab("Drab", plane, [*b, *reversed(spine), *reversed(curve(arch, 5))], 0.55, 0.02)
        # A deep chamfer around each opening to space.
        k.skin(
            "Drab dark",
            [plane.at(u, v, -0.75) for u, v in a],
            [plane.at(u, v, 0.03) for u, v in b],
            add(STILL, plane.normal, -0.2),
        )
        k.skin(
            "Gunmetal",
            [plane.at(u, v, 0.05) for u, v in b],
            [plane.at(u, v + 1.3, 0.05) for u, v in b],
            add(STILL, plane.normal, -0.08),
            0.01,
        )
    k.group = "Pillar"
    upper = [(293.4, 11), (326.6, 11), (367.6, 108.6), (332, 108.6), (278, 108.6), (242.6, 108.6)]
    port = [(302, 26), (318, 26), (340, 84), (336, 90), (272, 90), (268, 85)]
    k.frame("Drab", KITE, upper, port, 0.6, 0.025, 0.16)
    lower = [(243.2, 110), (368, 110), (369.6, 117), (318, 206), (288, 206), (243, 117)]
    port = [(271, 128), (334, 128), (338, 134), (311, 178), (297, 178), (267, 134)]
    k.frame("Drab", KITE, lower, port, 0.6, 0.025, 0.16)
    # Polished wear plates in the reveals of both ports.
    sill = [(270, 90.5), (337, 90.5), (344, 96), (339, 103.4), (271, 102.4), (265, 94)]
    k.slab("Raw steel", KITE, sill, 0.32, 0.03, 0.42)
    k.slab("Raw steel", KITE, [(265, 133), (271, 127), (290.5, 168), (284, 172)], 0.3, 0.03, 0.34)
    k.slab("Raw steel", KITE, [(334.5, 127), (342, 134), (320, 173), (312.5, 168.5)], 0.3, 0.03, 0.34)
    for a, b in (((301, 24.5), (266.5, 85)), ((319, 24.5), (342, 84)), ((301, 24.5), (319, 24.5))):
        k.tube("Gunmetal", [KITE.at(*a, 0.19), KITE.at(*b, 0.19)], 0.034, 8)
    for a, b in (
        ((256, 100), (290, 22)),
        ((330, 22), (360, 100)),
        ((250, 122), (284, 188)),
        ((362, 122), (324, 188)),
    ):
        rivets(k, "Gunmetal", KITE, a, b, 9, 0.026, 0.165)
    for a, b in ((274, 300), (306, 336)):
        k.slab("Drab dark", KITE, [(a, 111.5), (b, 111.5), (b, 121), (a, 121)], 0.03, 0.01, 0.185)
    # Seams and service plates over the broad arms.
    for plane, plates in (
        (
            LEFT,
            (
                ((120, 86), (176, 92), (174, 108), (120, 100)),
                ((256, 60), (272, 26), (277, 34), (262, 68)),
                ((214, 84), (232, 74), (236, 92), (220, 100)),
                ((262, 176), (276, 206), (274, 240), (263, 210)),
            ),
        ),
        (
            RIGHT,
            (
                ((338, 20), (344, 34), (352, 62), (347, 60)),
                ((374, 74), (386, 82), (384, 98), (373, 92)),
                ((334, 196), (347, 172), (350, 194), (337, 226)),
                ((560, 74), (640, 60), (640, 82), (562, 94)),
            ),
        ),
    ):
        for plate in plates:
            k.slab("Soot", plane, plate, 0.01, 0, 0.006)
            k.slab("Drab light", plane, shrink(plate, 0.9), 0.03, 0.006, 0.03)
    # Faded stencils. An arrow points to each passage.
    k.slab("Red stencil", RIGHT, [(355, 143), (365, 142.5), (365, 151), (355, 151.5)], 0.003, 0, 0.005)
    arrow = [(-5, 0), (-1, -3.4), (-1, -1.2), (5, -1.2), (5, 1.2), (-1, 1.2), (-1, 3.4)]
    k.slab("Pale stencil", LEFT, [(248 + u, 182 + v) for u, v in arrow], 0.003, 0, 0.005)
    k.slab("Pale stencil", RIGHT, [(341 - u, 209 + v) for u, v in arrow], 0.003, 0, 0.005)
    band = [(323.5, 219), (345, 218), (345, 222.5), (323.5, 224)]
    k.stripes("Hazard yellow", RIGHT, band, 4.4, 0.52, (1, 0.7), 0.006)


def archways(k):
    for name, plane, outer, inner, breaks, soffit, foot in (
        (
            "Port arch",
            LEFT,
            [(-6, 88), (60, 101), (120, 113), (165, 122), (187, 129)]
            + [(207, 143), (223, 162), (235, 189), (244, 221), (252, 251)],
            [(-6, 114), (60, 125), (120, 134), (163, 141), (181, 148)]
            + [(195, 160), (205, 175), (213, 196), (221, 222), (230, 251)],
            (0, 3, 6, 7, 9),
            [(-6, 122), (60, 131), (120, 139), (161, 146), (178, 153)]
            + [(190, 165), (199, 180), (207, 200), (215, 225), (224, 252)],
            [(229, 251.5), (253, 251.5), (226, 285), (190, 285)],
        ),
        (
            "Starboard arch",
            RIGHT,
            [(644, 92), (602, 98.6), (560, 105), (500, 114), (450, 121), (421, 127)]
            + [(396, 142), (378, 161), (365, 188), (356, 216), (348, 244)],
            [(644, 125), (602, 121), (560, 127), (500, 133), (465, 137), (440, 142)]
            + [(418, 155), (403, 174), (392, 199), (384, 221), (376, 246)],
            (0, 1, 5, 7, 8, 10),
            [(644, 130), (602, 126), (560, 132), (500, 139), (467, 143), (444, 149)]
            + [(424, 161), (410, 179), (399, 202), (391, 224), (383, 247)],
            [(347, 245.5), (377, 247.5), (416, 283), (368, 283)],
        ),
    ):
        k.group = name
        step = 5
        a, b, c = curve(outer, step), curve(inner, step), curve(soffit, step)
        k.slab("Soot", plane, [*a, *reversed(b)], 0.2, 0, 0.02)
        for i, j in zip(breaks, breaks[1:]):
            top, low = a[i * step : j * step + 1], b[i * step : j * step + 1]
            # Leave a dark seam at both edges and one end of each cast panel.
            t0, t1 = blend(top[0], top[1], 0.16), blend(low[0], low[1], 0.16)
            top, low = [t0, *top[1:]], [t1, *low[1:]]
            rim = [blend(p, q, 0.05) for p, q in zip(top, low)]
            sill = [blend(q, p, 0.05) for p, q in zip(top, low)]
            k.slab("Drab light", plane, [*rim, *reversed(sill)], 0.16, 0.014, 0.13)
            clamp = [top[-1], low[-1], blend(low[-1], low[-2], 0.5), blend(top[-1], top[-2], 0.5)]
            k.slab("Gunmetal", plane, clamp, 0.1, 0.008, 0.16)
            for t in (0.13, 0.87):
                for edge in (1, -3):
                    k.ball("Gunmetal", plane.at(*blend(top[edge], low[edge], t), 0.132), 0.024, 8)
        # Rolled lip, then a dark return into the passage.
        k.skin(
            "Gunmetal",
            [plane.at(u, v, 0.2) for u, v in b],
            [plane.at(u, v, 0.2) for u, v in c],
            add(STILL, plane.normal, -0.25),
            0.02,
        )
        k.slab("Drab", plane, foot, 0.4, 0.02, 0.3)
        k.slab("Drab dark", plane, shrink(foot, 3.2), 0.05, 0.02, 0.34)


def alcove(k):
    """A warm exit passage behind the information desk."""
    k.group = "Exit alcove"
    wall = through((214, 200, 12.8), (226, 252, 12.8), (120, 200, 16.6))
    skirt = through((226, 252, 12.8), (120, 252, 15.9), (196, 288, 12.0))
    roof = through((168, 146, 12.9), (40, 128, 12.2), (92, 180, 16.6))
    side = [(196, 158), (214, 196), (229, 252.5), (112, 252.5), (92, 176), (150, 160)]
    k.slab("Drab dark", wall, side, 0.12)
    k.slab("Drab", skirt, [(226, 252), (112, 252), (90, 290), (196, 290)], 0.12)
    k.slab("Soot", roof, [(-6, 118), (166, 142), (206, 186), (92, 186), (62, 156), (-6, 148)], 0.1, 0, -0.16)
    for i in range(7):
        t = i / 6
        a, b = blend((56, 138), (92, 182), t), blend((166, 146), (188, 172), t)
        k.slab("Drab", roof, [a, b, add(b, (2, 3.6)), add(a, (3, 4.6))], 0.13, 0.015, 0.02)
    # The oval hatch steps outward at the knee of the wall.
    k.slab("Soot", wall, [(144, 186), (172, 184), (197, 252.4), (157, 252.4)], 0.1, 0, 0.03)
    k.slab("Oxide", wall, [(147, 188), (157, 187), (169, 252), (159, 252)], 0.1, 0.02, 0.09)
    k.slab("Oxide", wall, [(158.5, 187), (170.5, 186), (194, 252), (170.5, 252)], 0.12, 0.03, 0.16)
    hatch = [(167, 208), (170, 204), (174, 205), (189, 246), (187, 250), (177, 250), (174, 246)]
    k.slab("Soot", wall, hatch, 0.02, 0, 0.166)
    k.slab("Oxide", wall, shrink(hatch, 1.0), 0.05, 0.015, 0.2)
    k.slab("Oxide", skirt, [(157, 253), (197, 253), (180, 286), (142, 286)], 0.14, 0.02, 0.16)
    plate = [(174, 258), (184, 258), (181, 277), (177, 280), (162, 280), (164, 268)]
    k.slab("Soot", skirt, plate, 0.02, 0, 0.166)
    k.slab("Oxide", skirt, shrink(plate, 1.0), 0.05, 0.015, 0.2)
    k.slab("Gunmetal", wall, [(144, 177), (161, 177), (164, 185), (143, 185)], 0.3, 0.04, 0.42)
    k.slab("Ember", wall, [(146, 180.6), (159, 180.6), (160, 184.2), (145.6, 184.2)], 0.05, 0.01, 0.46)
    k.stripes(
        "Hazard yellow", wall, [(144, 216), (148.4, 216), (158, 248), (152, 248)], 5, 0.5, (0.5, 1), 0.012
    )
    k.slab("Sodium", skirt, [(148.5, 256), (151, 256.6), (146, 263), (143.4, 262.4)], 0.02, 0, 0.03)
    for v in (226, 233, 241):
        k.box("Charred", wall.at(141, v, 0.1), (0.24, 0.14, 0.11), 0.02)
    k.tube("Gunmetal", [wall.at(141, 224, 0.2), wall.at(146, 248, 0.2)], 0.045, 10)
    # A pale strip of the docking ring shows beyond the inner arch.
    far = facing(18.5)
    a = curve([(-6, 151), (40, 156), (72, 166), (92, 182), (104, 204), (112, 232)], 5)
    b = curve([(-6, 166), (34, 172), (58, 182), (72, 194), (82, 212), (88, 232)], 5)
    k.slab("Oxide dark", far, [*a, *reversed(b)], 0.9, 0.03)
    k.slab("Bone", facing(20.5), [(-8, 160), (96, 160), (96, 236), (-8, 236)], 0.1)
    for i in range(4):
        u = -10 + 21 * i
        k.slab("Drab dark", facing(20.0), [(u, 158), (u + 8, 158), (u + 34, 200), (u + 26, 200)], 0.1)
    k.slab("Soot", facing(21.5), [(-30, 100), (230, 100), (230, 300), (-30, 300)], 0.1)


def hangar(k):
    """A ribbed tunnel, blast door and a second ring lost in cold haze."""
    k.group = "Hangar passage"
    roof = through((446, 150, 13.4), (404, 204, 14.2), (520, 158, 17.2))
    door = through((405, 200, 15.0), (405, 270, 15.0), (490, 200, 16.2))
    k.slab("Soot", roof, [(440, 138), (560, 134), (560, 200), (396, 208), (400, 180)], 0.1, 0, -0.2)
    starts = curve([(484, 141), (462, 146), (444, 154), (430, 165), (420, 178), (412, 192)], 3)
    ends = curve([(560, 150), (545, 157), (530, 166), (518, 177), (508, 190), (502, 204)], 3)
    for a, b in zip(starts[::2], ends[::2]):
        k.slab("Drab light", roof, [a, b, add(b, (-3, 3.6)), add(a, (-3.4, 4.6))], 0.16, 0.02)
    k.slab("Drab dark", door, [(398, 194), (496, 194), (500, 282), (390, 282)], 0.15, 0, -0.1)
    for bar in (
        ((407, 200), (460, 198), (462, 204), (407, 206)),
        ((407, 200), (420, 200), (423, 282), (402, 282)),
        ((459, 199), (470, 200), (490, 282), (474, 282)),
        ((428, 203.6), (431, 203.6), (424, 216), (421.4, 214)),
    ):
        k.slab("Charred", door, bar, 0.2, 0.03, 0.16)
    leaf = [(425, 205), (458, 205.5), (470.5, 239), (471, 271.6), (428, 276), (421, 240)]
    k.slab("Blast", door, leaf, 0.12, 0.03, 0.06)
    k.slab(
        "Gunmetal", door, [(423, 224.6), (465.4, 225.4), (466.2, 227.4), (422.6, 226.8)], 0.05, 0.01, 0.075
    )
    for outline, pitch, slant in (
        ([(423.4, 228), (463.6, 228.6), (443.6, 258.4)], 8.0, (1, 0.28)),
        ([(425, 260.4), (470.4, 258), (470.8, 271.2), (428, 275.4)], 7.0, (1, -0.42)),
    ):
        k.stripes("Hazard yellow", door, outline, pitch, 0.5, slant, 0.066)
        k.stripes("Hazard black", door, outline, pitch, 0.5, slant, 0.066, 0.5)
    k.slab("Charred", door, [(434, 194.6), (455, 195.6), (456, 202), (434, 201)], 0.3, 0.04, 0.42)
    k.slab("Relay", door, [(438, 197.4), (453, 198.2), (453, 200.8), (438, 200)], 0.05, 0.01, 0.46)
    for u, v in ((414, 206), (475.5, 212)):
        k.box("Charred", door.at(u, v + 3, 0.24), (0.34, 0.2, 0.56), 0.04)
        k.box("Sodium", door.at(u, v + 0.4, 0.36), (0.18, 0.06, 0.1), 0.02)
        k.box("Tube", door.at(u + 0.4, v + 6.4, 0.36), (0.1, 0.06, 0.12), 0.02)
    for v in (234, 246, 258, 268):
        k.box("Charred", door.at(412, v, 0.24), (0.3, 0.2, 0.16), 0.03)
        k.tube("Gunmetal", [door.at(409 + v % 3, v - 8, 0.34), door.at(410, v + 9, 0.34)], 0.05, 8)
    k.group = "Inner ring"
    ring = through((490, 200, 15.4), (490, 260, 15.4), (640, 200, 13.6))
    outer = [(482, 282), (485, 240), (489, 204), (503, 180), (527, 162), (560, 153), (600, 149), (646, 147)]
    inner = [(506, 282), (505, 246), (511, 216), (524, 194), (546, 181), (574, 175), (604, 172.6), (646, 171)]
    outer, inner = curve(outer, 5), curve(inner, 5)
    k.slab("Slate", ring, [*outer, *reversed(inner)], 0.4, 0.03)
    k.skin(
        "Gunmetal",
        [ring.at(u, v, 0.1) for u, v in inner],
        [ring.at(u + 1.6, v + 2.0, 0.1) for u, v in inner],
        add(STILL, ring.normal, -1.4),
        0.02,
    )
    for i in range(3, len(outer) - 2, 6):
        a, b = blend(outer[i], inner[i], 0.1), blend(outer[i], inner[i], 0.9)
        c, d = blend(outer[i + 1], inner[i + 1], 0.9), blend(outer[i + 1], inner[i + 1], 0.1)
        k.slab("Charred", ring, [a, b, blend(b, c, 0.4), blend(a, d, 0.4)], 0.1, 0.01, 0.04)
    dark = [(480, 128), (650, 118), (650, 150), (600, 151), (560, 155), (527, 164), (500, 184)]
    k.slab("Soot", ring, dark, 0.2, 0, -0.5)
    for a, b in (
        ((548, 140), (650, 143)),
        ((540, 153), (572, 137)),
        ((575, 137), (650, 128)),
        ((520, 141), (553, 153)),
    ):
        k.tube("Charred", [ring.at(*a, 0.12), ring.at(*b, 0.12)], 0.075, 8)
    lamps(k, ring, [(591, 159), (626, 157), (626, 166.6), (592, 168.6)], 0.3)
    k.slab("Tube", ring, [(598, 174), (629, 172), (629, 173.2), (598, 175.2)], 0.03, 0.004, 0.2)
    # Successive ribs carry the eye down the curve of the bay.
    for depth, shift in ((19, 9), (23, 20), (28, 32)):
        a = [(u + shift, 206 + (v - 206) * (1 - shift / 120)) for u, v in inner]
        k.slab("Slate", facing(depth), [*a, *((u + 5, v + 5) for u, v in reversed(a))], 0.5, 0.03)
    bay = through((500, 262, 16.4), (640, 262, 15.4), (560, 246, 24))
    k.slab("Bay floor", bay, [(488, 290), (646, 290), (646, 246), (512, 246)])
    k.slab("Tube", facing(20), [(533, 209.6), (541, 209.6), (541, 212), (533, 212)])
    k.slab("Tube", facing(22), [(551.6, 219), (553.4, 219), (553.4, 221), (551.6, 221)])


def ceiling(k):
    k.group = "Overhead displays"
    for name, plane, rim, clips in (
        ("Station", through((20, -4, 5.4), (153, 43, 6.7), (-10, 53, 5.8)), (0.055, 0.12), (0.42, 0.8)),
        ("Fuel", through((390, 84, 8.0), (453, 71, 7.3), (405, 119, 8.35)), (0.15, 0.16), (0.2, 0.72)),
        ("Link", through((553, 51, 6.3), (629, 37, 5.55), (565, 96, 6.6)), (0.13, 0.15), (0.2,)),
    ):
        quad = SCREENS[name]
        cabinet(k, plane, quad, rim, 0.45, "Charred", "Gunmetal", 0.07)
        k.tube("Gunmetal", [plane.at(*inside(quad, s, -0.2), -0.05) for s in (-0.02, 1.0)], 0.035, 8)
        k.tube("Raw steel", [plane.at(*inside(quad, s, 1.17), 0.05) for s in (-0.05, 1.05)], 0.012, 8)
        for s in clips:
            k.box("Charred", plane.at(*inside(quad, s, -0.26), -0.1), (0.24, 0.2, 0.13), 0.02)
            for d in (-0.03, 0.03):
                x, y, z = plane.at(*inside(quad, s + d, -0.3), -0.12)
                k.box("Gunmetal", (x, y, z + 0.09), (0.055, 0.07, 0.17), 0.01)
    k.group = "Overhead services"
    k.slab("Drab", RIGHT, [(478, 78), (560, 64), (566, 98), (482, 110)], 0.2, 0.03, 0.24)
    k.stripes("Hazard yellow", RIGHT, [(493, 80), (533, 74), (534, 81), (494, 88)], 9, 0.5, (1, 0.7), 0.245)
    k.stripes(
        "Hazard yellow", RIGHT, [(486, 101), (556, 90), (557, 94), (487, 105.4)], 9, 0.45, (1, 0.7), 0.245
    )
    k.slab("Gunmetal", RIGHT, [(486, 98), (556, 87), (556, 88.6), (486, 99.8)], 0.06, 0.01, 0.3)
    for u, v in ((482, 74), (549, 66)):
        k.tube("Gunmetal", [RIGHT.at(u, v, 0.6), RIGHT.at(u + 5, v + 32, 0.6)], 0.05, 8)
        k.tube("Gunmetal", [RIGHT.at(u + 3, v - 2, 0.6), RIGHT.at(u + 8, v + 30, 0.6)], 0.025, 8)
    lamps(k, RIGHT, [(492, 56), (542, 47), (544, 57), (491, 66)], 0.5, "Tube", ((0.04, 0.96),))
    lamps(k, LEFT, [(70, 111), (118, 119), (117, 134), (71, 128)], 0.34)
    lamps(k, RIGHT, [(492, 121), (539, 116), (540, 128), (493, 133)], 0.34)
    k.slab("Tube", RIGHT, [(504, 142), (546, 138.4), (546, 139.8), (504, 143.4)], 0.03, 0.004, 0.3)
    k.slab("Tube", LEFT, [(66, 134.6), (103, 140.6), (103, 142), (66, 136)], 0.03, 0.004, 0.3)
    k.stripes("Hazard yellow", LEFT, [(62, 83), (126, 92), (126, 98), (62, 89)], 15, 0.5, (1, -0.6), 0.008)
    # Woven supply hoses hang loose between the junction boxes.
    upper = [(4, 68), (30, 79), (58, 92), (92, 102), (130, 106.5), (166, 106)]
    upper += [(190, 105), (202, 112), (207, 126), (215, 137), (226, 137), (231, 128)]
    under = [
        (10, 72),
        (36, 85),
        (62, 95),
        (96, 104.6),
        (134, 109),
        (168, 107.6),
        (196, 107),
        (206, 114),
        (213, 122),
    ]
    starboard = [
        (330, -6),
        (337, 14),
        (346, 38),
        (354, 64),
        (361, 86),
        (368, 102),
        (378, 109.5),
        (389, 107),
        (402, 97),
    ]
    for finish, plane, path, radius in (
        ("Hose", LEFT, upper, 0.052),
        ("Hose", LEFT, under, 0.04),
        ("Charred", LEFT, [(-6, 71), (30, 84), (70, 96), (106, 100), (128, 104)], 0.045),
        ("Hose", RIGHT, starboard, 0.05),
    ):
        line = [plane.at(u, v, 0.26 + 0.05 * sin(i * 0.11)) for i, (u, v) in enumerate(curve(path, 12))]
        k.tube(finish, line, radius, 10, 0.24)
    for u, v, w, h in ((190, 114, 0.5, 0.36), (222, 123, 0.38, 0.62), (4, 74, 0.36, 0.3)):
        x, y, z = LEFT.at(u, v, 0.12)
        k.box("Brass", (x, y, z), (w, 0.26, h), 0.04)
        k.box("Charred", (x, y - 0.12, z), (w * 0.62, 0.05, h * 0.6), 0.01)
        k.box("Ember", (x, y - 0.15, z), (w * 0.4, 0.04, h * 0.34), 0.01)
    k.ball("Raw steel", LEFT.at(234, 107, 0.2), 0.31)
    k.ball("Tube", LEFT.at(237.2, 107, 0.42), 0.12, 18)
    # Hydraulic latches beside the pillar.
    for plane, u, v, s in ((LEFT, 243, 139, 1), (RIGHT, 379, 119, -1)):
        for dv, w, h in ((0, 0.24, 0.2), (12, 0.18, 0.2), (24, 0.36, 0.22)):
            k.box("Charred", plane.at(u + s * dv * 0.08, v + dv, 0.14), (w, 0.26, h), 0.03)
        for du in (-2, 2):
            k.tube("Gunmetal", [plane.at(u + du, v, 0.2), plane.at(u + du + s * 2, v + 25, 0.2)], 0.038, 8)
    k.box("Drab light", RIGHT.at(353, 168, 0.14), (0.38, 0.3, 0.6), 0.04)
    k.box("Tube", RIGHT.at(351.4, 168, 0.32), (0.1, 0.04, 0.28), 0.012)
    k.tube(
        "Charred",
        [RIGHT.at(u, v, 0.06) for u, v in ((358, 164), (368, 164), (370, 156), (370, 130))],
        0.03,
        8,
    )


def gangway(k):
    """A lit service stair runs under the pillar toward the chart."""
    k.group = "Gangway"
    far = facing(16)
    k.slab("Soot", facing(17), [(276, 196), (332, 196), (332, 286), (276, 286)], 0.1)
    k.slab("Drab dark", far, [(286, 206), (318, 206), (320, 224), (284, 224)], 0.2, 0.02)
    k.slab("Oxide", far, [(291, 209), (313, 209), (314, 217), (290, 217)], 0.05, 0.01, 0.04)
    k.slab("Frosted", KITE, [(293, 179), (307, 179), (309, 193), (295, 193)], 0.1, 0.02, 0.42)
    ramp = through((284, 224, 15.6), (320, 224, 15.6), (266, 264, 12.6))
    k.slab("Drab light", ramp, [(285, 223), (319, 223), (344, 268), (262, 268)], 0.1, 0.02)
    for i in range(5):
        v, half = 228 + i * 6.4, 9 + i * 2.1
        tread = [(302 - half, v), (302 + half, v), (302.8 + half, v + 2), (301.2 - half, v + 2)]
        k.slab("Tread", ramp, tread, 0.05, 0.004, 0.03)
    k.tube(
        "Charred", [ramp.at(u, v, 0.04) for u, v in ((290, 262), (295, 252), (312, 252), (318, 262))], 0.03, 8
    )


def decks(k):
    k.group = "Pit floor"
    k.box("Soot", (0, 6, -0.17), (24, 13.6, 0.24))
    # Uneven octagonal plates leave wide dark seams around the console.
    plates = (
        [(45, 419), (126, 383), (170, 401), (236, 427), (185, 465)],
        [(188, 466), (240, 427), (258, 412), (318, 460)],
        [(262, 410), (352, 383), (398, 360), (455, 406), (323, 458)],
        [(320, 464), (458, 408), (520, 500), (300, 520)],
        [(186, 468), (316, 464), (290, 540), (120, 540)],
        [(42, 423), (182, 469), (110, 540), (-80, 540), (-60, 460)],
        [(-60, 340), (100, 334), (166, 328), (150, 372), (124, 380), (42, 416), (-60, 440)],
        [(400, 357), (404, 326), (470, 330), (560, 332), (540, 400), (460, 404)],
        [(-60, 312), (172, 309), (167, 325), (100, 331), (-60, 337)],
        [(384, 310), (560, 311), (560, 329), (470, 327), (394, 323)],
    )
    for i, plate in enumerate(plates):
        k.slab("Floor plate" if i in (1, 2, 3, 7, 9) else "Floor plate dark", FLOOR, plate, 0.05, 0.012, 0.03)
    for quad in (
        ((160, 396), (188, 404), (150, 438), (120, 424)),
        ((186, 418), (216, 428), (182, 452), (154, 446)),
        ((366, 392), (394, 410), (366, 440), (336, 420)),
        ((96, 304), (142, 303), (150, 322), (110, 326)),
        ((416, 342), (450, 342), (452, 350), (412, 350)),
    ):
        k.slab("Scuff", FLOOR, quad, 0.004, 0, 0.034)
    for u, v in (
        (60, 420),
        (120, 392),
        (200, 456),
        (300, 452),
        (400, 420),
        (440, 402),
        (270, 418),
        (350, 392),
    ):
        k.drum("Gunmetal", FLOOR.at(u, v, 0.035), 0.022, 0.012, count=10)
    k.group = "Raised deck"
    k.box("Soot", (0, 12.7, 0.2), (26, 2.0, 0.4))
    k.box("Drab dark", (0, 16.4, 0.38), (30, 9.6, 0.08))
    for i in range(-7, 8):
        k.box("Floor plate", (i * 1.55 + 0.3, 12.4, 0.43), (1.52, 1.56, 0.05), 0.012)
        k.box("Charred", (i * 1.55 + 0.3, 11.72, 0.2), (1.4, 0.1, 0.26), 0.02)
    k.box("Bone", (-5.6, 11.6, 0.44), (7.4, 0.12, 0.1), 0.02)
    k.box("Gunmetal", (4.6, 11.6, 0.44), (10.6, 0.12, 0.1), 0.02)
    # Low amber lights mark the step down into the pit.
    for u0, count in ((391, 4), (152, 2), (30, 2)):
        for i in range(count):
            u = u0 + i * 13
            k.slab(
                "Charred", RISER, [(u - 1, 300), (u + 11, 300), (u + 11, 312), (u - 1, 312)], 0.12, 0.02, 0.08
            )
            k.slab("Sodium", RISER, [(u, 303), (u + 10, 303), (u + 10, 306), (u, 306)], 0.03, 0.005, 0.11)
    k.group = "Loading ramps"
    ramp = through((404, 324, 10.0), (470, 327, 9.8), (472, 284, 12.4))
    k.slab("Drab", ramp, [(462, 284), (520, 284), (520, 330), (404, 323)], 0.1, 0.02)
    k.slab("Charred", ramp, [(404, 323), (520, 330), (520, 333), (404, 326)], 0.1, 0.01)
    mark = [(431, 318.8), (454, 319.6), (456, 321.6), (430, 320.8)]
    k.stripes("Hazard yellow", ramp, mark, 6, 0.6, (1, 0.8), 0.006)
    ramp = through((30, 324, 10.0), (100, 330, 9.6), (70, 294, 12.2))
    k.slab("Drab dark", ramp, [(28, 304), (100, 333), (176, 326), (140, 296)], 0.1, 0.02)


def information(k):
    """Options and news share a long desk against the port wall."""
    k.group = "Information desk"
    front = [(-8, 184), (85, 191), (111, 202), (119, 215), (140, 262), (144, 287), (-8, 297)]
    k.slab("Plate", KIOSK, front, 1.1, 0.03)
    hood = [
        (-8, 177),
        (6, 178),
        (10, 187),
        (86, 190),
        (113, 201),
        (120, 213),
        (110, 206),
        (84, 197),
        (-8, 194),
    ]
    k.slab("Charred", KIOSK, hood, 1.2, 0.03, 0.16)
    k.slab("Soot", KIOSK, [(-8, 199), (84, 200), (112, 206), (125, 251), (-8, 253)], 0.03, 0, 0.02)
    k.slab("Charred", KIOSK, [(-8, 250), (125, 248), (128, 256), (-8, 259)], 0.2, 0.03, 0.2)
    cabinet(k, KIOSK.shifted(0.1), SCREENS["Options"], (0.12, 0.12), 0.2)
    cabinet(k, KIOSK.shifted(0.1), SCREENS["News"], (0.13, 0.12), 0.2)
    k.slab("Charred", KIOSK, [(56, 208), (66, 208), (66, 230), (56, 230)], 0.1, 0.02, 0.14)
    k.slab("Gunmetal", KIOSK, [(57, 210), (65, 210), (65, 216), (57, 216)], 0.03, 0.01, 0.17)
    k.slab("Charred", KIOSK, [(56, 238), (68, 238), (68, 247), (56, 247)], 0.06, 0.02, 0.12)
    for i, tone in enumerate(("Pip amber", "Pip", "Pip red")):
        u = 58 + 3.2 * i
        k.slab(tone, KIOSK, [(u, 241), (u + 2.4, 241), (u + 2.4, 244), (u, 244)], 0.02, 0, 0.15)
    louvres(k, KIOSK, [(4, 259), (51, 257.4), (54, 293), (4, 295)], 5, "Plate", 0.24, 0.09)
    k.slab("Plate", KIOSK, [(54.6, 257.4), (74, 257), (79, 291), (57, 292.4)], 0.08, 0.015, 0.09)
    k.slab("Plate", KIOSK, [(75, 257), (106, 256.6), (114, 289), (80, 291)], 0.08, 0.015, 0.09)
    for u, v in ((90, 266), (92, 277)):
        k.slab("Gunmetal", KIOSK, [(u, v), (u + 7, v), (u + 7, v + 1), (u, v + 1)], 0.03, 0.004, 0.11)
    louvres(k, KIOSK, [(107.6, 257), (131, 257), (143, 287), (115.6, 288.4)], 5, "Plate", 0.24, 0.09)


def bay(k, rng, plane, quad, depth=0.36):
    """An open instrument recess with sloping switch banks."""
    rear = plane.shifted(-depth)
    small = patch(quad, 0.07, 0.06, 0.93, 0.84)
    k.slab("Console blue", rear, patch(quad, -0.1, -0.1, 1.1, 1.1), 0.03)
    front = [plane.at(u, v, 0.01) for u, v in quad]
    back = [rear.at(u, v, 0.02) for u, v in small]
    for i in range(4):
        j = (i + 1) % 4
        k.skin("Console blue", [front[i], front[j]], [back[i], back[j]], add(STILL, plane.normal, -0.01))
    # Rows of keys on the sill, and pilot lamps along the top.
    sill = [blend(front[3], back[3], t) for t in (0.12, 0.92)] + [
        blend(front[2], back[2], t) for t in (0.12, 0.92)
    ]
    tones = ("Pip", "Pip amber", "Pip green", "Gunmetal", "Gunmetal", "Charred")
    for row in range(4):
        a, b = blend(sill[0], sill[1], (row + 0.3) / 4), blend(sill[2], sill[3], (row + 0.3) / 4)
        for col in range(13):
            if rng.random() > 0.24:
                at = add(blend(a, b, (col + 0.6) / 13.2), (0, 0, 0.014))
                k.box(rng.choice(tones), at, (0.05, 0.03, 0.026), 0.004)
    switches(k, rng, rear, patch(small, 0.03, 0.02, 0.97, 0.12), 15, 1, 0.02, 0.6, (0.42, 0.5))


def command(k):
    """A dark, faceted chart table. The projected globe floats over its rear plinth."""
    rng = Random(4)
    k.group = "Command console"
    for plane, outer, inner in (
        (
            PORT,
            [(181, 285), (256, 291), (250, 345), (163, 334)],
            [(191, 289), (243, 292.6), (229, 339.6), (188, 334.6)],
        ),
        (
            STARBOARD,
            [(256, 291), (342, 284), (345, 331.6), (250, 345)],
            [(264, 292.4), (339, 287), (341.6, 332), (262, 341)],
        ),
        (
            STARBOARD,
            [(355, 282.8), (381, 280.8), (395, 321), (355, 329)],
            [(357.6, 285), (379, 283.4), (388.6, 319), (357.6, 325)],
        ),
    ):
        k.frame("Plate", plane, outer, inner, 0.09, 0.012, 0.02)
        bay(k, rng, plane, inner)
    cabinet(k, PORT.shifted(-0.17), SCREENS["Scope"], (0.08, 0.08), 0.12, lip=0.03)
    cabinet(k, STARBOARD.shifted(-0.17), SCREENS["Signal"], (0.05, 0.08), 0.12, lip=0.03)
    # Status caps flank each repeater inside the shadow of the hood.
    for plane, quad, columns, rows in (
        (PORT, [(233, 295), (241, 295.6), (231, 330), (229, 330)], 4, 12),
        (PORT, [(197, 293), (238, 295.6), (237, 298), (196, 295.6)], 16, 2),
        (STARBOARD, [(267, 294.6), (281, 293.4), (276, 334), (266, 335)], 5, 12),
        (STARBOARD, [(329, 291), (338, 290), (339, 326), (329, 327)], 4, 12),
        (STARBOARD, [(284, 292.4), (328, 289.4), (328, 292.4), (284, 295.6)], 20, 2),
    ):
        k.slab("Console blue", plane, quad, 0.03, 0.004, -0.19)
        switches(k, rng, plane, quad, columns, rows, -0.18, 0.7, (0.55, 0.4))
    # A fixed pressure dial fills the third bay. The program does not drive it.
    cabinet(
        k,
        STARBOARD.shifted(-0.13),
        [(361, 291), (377, 289.6), (383, 312), (361, 315)],
        (0.08, 0.08),
        0.12,
        lip=0.03,
    )
    dial = [(371 + 6 * cos(tau * i / 28), 302 + 7.6 * sin(tau * i / 28)) for i in range(29)]
    k.tube("Pip green", [STARBOARD.at(u, v, -0.125) for u, v in dial], 0.004, 6)
    k.tube("Pip green", [STARBOARD.at(371, 302, -0.125), STARBOARD.at(375, 297, -0.125)], 0.003, 6)
    # Lower armour folds outward to a black foot rail.
    k.slab("Charred", PORT, [(163, 334), (250, 345), (247, 399), (141, 380)], 0.3, 0.01)
    k.slab("Charred", STARBOARD, [(250, 345), (395, 321), (406, 363.6), (247, 399)], 0.3, 0.01)
    k.slab("Gunmetal", PORT, [(161, 333), (250.4, 344.4), (250, 349.6), (159.6, 337.4)], 0.08, 0.014, 0.05)
    k.slab(
        "Gunmetal", STARBOARD, [(250, 344.4), (396, 320), (397.4, 324.4), (249.6, 349.6)], 0.08, 0.014, 0.05
    )
    for plane, quad in (
        (PORT, [(159, 340), (178, 342.4), (168, 384), (142, 379)]),
        (PORT, [(228, 349), (249.4, 351.6), (246.8, 397), (222, 393)]),
        (STARBOARD, [(250.4, 351.6), (279.4, 346.6), (279, 390.6), (247.6, 397)]),
        (STARBOARD, [(312.4, 341), (344, 335.6), (348, 375), (314.6, 382.6)]),
        (STARBOARD, [(380.6, 329), (396.6, 326), (406, 362.6), (390, 366)]),
    ):
        louvres(k, plane, quad, 5, "Plate", 0.2, 0.07)
    for plane, quad in (
        (PORT, [(179, 342.6), (197, 345), (187, 387), (169, 384)]),
        (PORT, [(198, 345), (227, 348.6), (221, 393.4), (188, 387.4)]),
        (STARBOARD, [(281, 346.4), (311, 341.4), (313.6, 383), (281, 390)]),
        (STARBOARD, [(345.4, 335.4), (359, 333), (366, 371.4), (350, 375)]),
        (STARBOARD, [(360, 333), (379.4, 329.6), (389, 366.6), (367, 371.4)]),
    ):
        k.slab("Plate", plane, quad, 0.08, 0.014, 0.07)
    for plane, u, v, fall in (
        (PORT, 205, 361, 1),
        (PORT, 202, 375, 1),
        (STARBOARD, 295, 358, -1),
        (STARBOARD, 295, 372, -1),
        (STARBOARD, 371, 342, -1),
        (STARBOARD, 374, 354, -1),
    ):
        k.slab(
            "Soot", plane, [(u, v), (u + 7, v + fall), (u + 7, v + fall + 1.2), (u, v + 1.2)], 0.03, 0, 0.076
        )
    edge = [PORT.at(256, 290.6, 0.02), PORT.at(250.4, 345, 0.03), PORT.at(247.2, 400, 0.03)]
    k.tube("Gunmetal", edge, 0.024, 10)
    k.slab("Soot", PORT, [(136, 381), (247, 400), (247, 407), (136, 387)], 0.5, 0.01, 0.03)
    k.slab("Soot", STARBOARD, [(247, 400), (409, 364), (409, 370), (247, 407)], 0.5, 0.01, 0.03)
    # Folded roof plates, sill and the dark conduit tower at the break.
    front = [PORT.at(181, 285, 0.03), PORT.at(256, 291, 0.03), STARBOARD.at(341, 284, 0.03)]
    ridge = [point(222, 270, 7.9), point(268, 268, 7.7), point(336, 266.6, 8.3)]
    down = (0, 0, -0.08)
    for i in (0, 1):
        k.skin("Plate", [front[i], front[i + 1]], [ridge[i], ridge[i + 1]], down, 0.012)
    k.skin("Plate", ridge, [point(232, 268, 9), point(268, 264, 9), point(334, 264, 9)], down, 0.01)
    lid = [STARBOARD.at(355.4, 282.4, 0.03), STARBOARD.at(382, 280.6, 0.03)]
    k.skin("Plate", lid, [point(356, 269, 8.9), point(364, 270, 8.9)], down, 0.012)
    k.slab("Charred", STARBOARD, [(342, 270), (355, 268), (355.4, 330), (344.6, 332)], 0.4, 0.02, 0.06)
    k.slab("Gunmetal", STARBOARD, [(345, 276), (352, 275), (352.6, 322), (346.6, 323.6)], 0.06, 0.01, 0.085)
    k.slab("Soot", STARBOARD, [(346.4, 279), (350.8, 278.4), (351.4, 319), (347.8, 320)], 0.03, 0.004, 0.092)
    k.slab("Charred", facing(8.6), [(256, 264.4), (344, 264.4), (344, 274), (256, 274)], 1.2, 0.02)
    k.slab("Bone", facing(8.5), [(255, 262.6), (345, 262.6), (345, 264.6), (255, 264.6)], 1.3, 0.012)
    k.ring("Gunmetal", point(294, 262, 9.0), 0.58, 0.46, 0.035, count=48)
    k.ring("Relay dim", point(294, 261.6, 9.0), 0.5, 0.475, 0.04, count=48)


def workstation(k):
    """The close double terminal and its storage rack."""
    rng = Random(77)
    k.group = "Terminal hood"
    crown = through((543, 254, 4.7), (640, 255, 4.35), (514, 284, 3.72))
    for quad in (
        [(543, 254), (569, 254), (539, 284.4), (514, 284)],
        [(570, 254), (640, 255), (628, 288), (540, 284.6)],
        [(641, 255), (680, 255), (680, 290), (629, 288)],
    ):
        k.slab("Bone", crown, quad, 0.14, 0.02)
    lip = upright(crown.at(514, 284), crown.at(628, 288))
    edge = [(514, 284.6), (539, 285.2), (680, 291.6), (680, 299), (539, 293.4), (514, 292.6)]
    k.slab("Charred", lip, edge, 0.2, 0.014, 0.02)
    k.slab("Tube", lip, [(567, 288.6), (600.6, 290.2), (600.6, 293), (567, 291.6)], 0.03, 0.005, 0.04)
    for u in (538.6, 628):
        k.slab("Soot", lip, [(u, 284), (u + 0.8, 284), (u + 0.8, 301), (u, 301)], 0.02, 0, 0.026)
    shelf = through((497, 271, 4.7), (461, 292, 3.72), (540, 297, 3.55))
    k.slab(
        "Bone", shelf, [(497, 271), (530, 271), (512, 294), (545, 297.4), (538, 297), (461, 292)], 0.06, 0.012
    )
    brow = upright(shelf.at(461, 292), shelf.at(538.4, 296.6))
    k.slab("Bone", brow, [(461, 292), (538.4, 296.6), (538.4, 304), (461, 299.4)], 0.18, 0.016, 0.03)
    k.slab("Bone", brow, [(539.4, 296.8), (680, 304), (680, 312.4), (539.4, 304.2)], 0.18, 0.016, 0.03)
    under = through((461, 299, 3.7), (538, 304, 3.52), (466, 315, 3.95))
    k.slab("Soot", under, [(461, 299), (544, 304), (680, 312), (680, 334), (545, 321), (466, 315)], 0.012)
    k.group = "Terminal"
    board = through((470, 316, 3.86), (644, 331, 3.64), (478, 345, 3.52))
    k.slab("Console blue", board, [(466, 314), (680, 334), (680, 372), (462, 348)], 0.08)
    switches(k, rng, board, [(487, 320), (538, 325), (538, 336), (487, 331)], 26, 4, 0.012, 0.66)
    switches(k, rng, board, [(556, 326), (616, 331), (616, 342), (556, 337)], 30, 4, 0.012, 0.66)
    k.slab("Soot", board, [(544, 321), (551, 321.6), (561, 340), (554, 341)], 0.1, 0.01, 0.06)
    for u, v in ((479.6, 324), (623, 337)):
        x, y, z = board.at(u, v, 0.03)
        for i in range(4):
            k.drum("Gunmetal", (x, y - 0.012 * i, z), 0.036 - 0.004 * i, 0.03, "y", 0.004, 20)
    k.slab(
        "Drab light",
        FACE,
        [(465, 316), (470, 317), (474, 338), (463, 386), (458, 386), (461, 330)],
        0.4,
        0.012,
    )
    for name, outer, strip in (
        (
            "Board",
            [(476, 333.6), (549, 341.6), (537, 395.4), (462, 385)],
            [(476.6, 336), (487, 337), (476.6, 383.6), (464.6, 382)],
        ),
        (
            "File",
            [(558, 341.6), (640, 351), (632, 408), (543, 396)],
            [(559, 344), (569, 345), (562, 395.6), (546, 393.4)],
        ),
    ):
        k.slab("Raw bezel", FACE, outer, 0.12, 0.02, 0.02)
        cabinet(k, FACE.shifted(0.05), SCREENS[name], (0.055, 0.07), 0.04, "Raw bezel", "Gunmetal", 0.035)
        k.slab("Raw bezel", FACE, strip, 0.04, 0.008, 0.045)
        for i in range(7):
            for j in (0, 1):
                if i == 4 and j == 0:
                    continue
                tone = rng.choice(("Key white", "Key white", "Key red", "Key amber"))
                top = 0.05 + i * 0.133
                cap = patch(strip, 0.12 + 0.42 * j, top, 0.46 + 0.42 * j, top + 0.075)
                k.slab(tone, FACE, cap, 0.03, 0.004, 0.064)
        k.slab("Soot", FACE, patch(outer, 0.2, 0.93, 0.6, 0.945), 0.01, 0, 0.022)
        k.slab("Soot", FACE, patch(outer, 0.34, 0.965, 0.8, 0.98), 0.01, 0, 0.022)
    k.slab("Drab light", FACE, [(549.6, 341), (557, 342), (542.6, 396), (537.6, 395.4)], 0.2, 0.01, 0.012)
    k.slab("Drab light", FACE, [(640.6, 351), (680, 356), (680, 414), (632.6, 408)], 0.2, 0.01, 0.012)
    k.group = "Terminal shelf"
    ledge = through((460, 387, 3.15), (644, 415, 2.95), (450, 404, 2.76))
    nose = upright(ledge.at(449, 404), ledge.at(625, 432))
    tops = [
        (459, 386.6),
        (489, 391),
        (513, 395),
        (537, 398.6),
        (575, 404.4),
        (602, 408.4),
        (628, 412.4),
        (680, 420),
    ]
    fronts = [
        (449, 404),
        (482, 409),
        (506, 413),
        (531, 417),
        (570, 423),
        (598, 427.6),
        (625, 432),
        (680, 440.6),
    ]
    for i in range(7):
        a, b, c, d = tops[i], tops[i + 1], fronts[i + 1], fronts[i]
        raised = 0.007 * (i % 2)
        k.slab(
            "Bone",
            ledge,
            [add(a, (0.5, 0)), add(b, (-0.5, 0)), add(c, (-0.5, 0)), add(d, (0.5, 0))],
            0.03,
            0.01,
            raised,
        )
        k.slab(
            "Bone",
            nose,
            [add(d, (0.5, 0)), add(c, (-0.5, 0)), add(c, (-0.7, 5.2)), add(d, (0.3, 4.6))],
            0.04,
            0.008,
            raised + 0.012,
        )
    k.group = "Bottle rack"
    rack = upright(point(450, 408, 2.86), point(640, 438, 2.68))
    k.slab("Soot", rack.shifted(-0.5), [(449, 400), (700, 430), (700, 540), (440, 540)])
    for post in (
        [(449, 413), (457, 414.4), (451, 500), (442, 500)],
        [(519, 419), (537, 422), (535, 500), (515, 500)],
        [(612, 433), (626, 435.4), (627, 500), (612, 500)],
    ):
        k.slab("Drab light", rack, post, 0.5, 0.012)
    k.slab("Drab light", rack, [(450, 410), (680, 445), (680, 450), (449, 415)], 0.05, 0.012)
    k.slab("Soot", rack, [(526.4, 420.4), (527.2, 420.6), (525, 500), (524, 500)], 0.02, 0, 0.004)
    for left, right, v0, slope in ((452, 520, 415, 0.13), (534, 614, 427, 0.15), (624, 690, 441, 0.15)):
        for row in range(4):
            top = v0 + 22.6 * row
            for i in range(3):
                u = left + (right - left) * (i + 0.62) / 3.2
                x, y, z = rack.at(u, top + 13.4 + slope * (u - left), -0.05)
                r = 0.047
                shape = [(-0.25, 0.004), (-0.245, r * 0.5), (-0.225, r * 0.86), (-0.18, r), (0.2, r)]
                k.lathe("Bottle", (x, y + 0.2, z), "y", shape, 24, 0, False)
            pts = []
            for i in range(13):
                t = i / 12
                u = left - 2 + (right - left + 4) * t
                pts.append((u, top + 20.6 + slope * (u - left) + 1.5 * sin(t * tau * 1.5)))
            k.slab("Drab light", rack, [*pts, *(add(p, (0, 4.6)) for p in reversed(pts))], 0.42, 0.006)


def stars(k):
    """Sparse points of light behind the ports."""
    rng = Random(21)
    k.group = "Deep space"
    far = facing(160)
    for _ in range(210):
        u, v = rng.uniform(140, 646), rng.uniform(-10, 180)
        r = rng.choice((0.13, 0.13, 0.17, 0.17, 0.24))
        tone = rng.choice(("Star", "Star dim", "Star dim"))
        k.slab(tone, far, [(u - r, v), (u, v - r), (u + r, v), (u, v + r)], 0.01)


def alpha():
    k = Set()
    for part in (
        bulkhead,
        archways,
        alcove,
        hangar,
        ceiling,
        gangway,
        decks,
        information,
        command,
        workstation,
        stars,
    ):
        part(k)
    return k

"""Quarantine dock. An original pirate berth set for a fixed camera.

The berth keeps the layout that players know: two riveted steel monoliths with
green display bays, slanted pedestals on the port side, ladders in front of a
green-lit hangar door, a small orange-lit exit, and power lines that hang from
the trusses and snake over a wet deck. Every part is modeled here, and no
retail artwork is used.
"""

from math import cos, sin, tau
from random import Random

from .fittings import bead, face, hang, level, ragged, rivets, rod
from .sightline import FLOOR, Set, add, blend, curve, facing, inside, patch, point, through, upright

# Corners of the live glass, clockwise from the top left, in the 640 by 480
# station layout. Each display stays dark until the game draws on it.
SCREENS = {
    "News": ((408, 97), (438, 90), (445, 108.6), (407, 117.6)),
    "Contracts": ((412, 202.4), (454, 197.6), (454.6, 248), (412, 249.6)),
    "Pilot": ((292, 208.6), (314, 206.6), (314.4, 243.6), (292.6, 246)),
    "Map": ((150, 290), (198, 289.4), (212.6, 321), (163, 324.4)),
    "Network": ((1, 362), (67, 355.6), (81.4, 402), (1, 416)),
}
SIGNS = ()

# The near monolith stands with one corner toward the camera, and so does the far one.
NEAR = upright(point(388, 377, 6.16), point(475, 389, 5.75))
FLANK = upright(point(475, 389, 5.75), point(524, 370, 6.42))
FAR = upright(FLOOR.at(276, 344), FLOOR.at(318, 349))
REAR = upright(FLOOR.at(318, 349), FLOOR.at(388, 340))
GATE = facing(10.4)
BACK = facing(10.6)
EXIT = upright(FLOOR.at(540, 331), FLOOR.at(640, 335))
CHART = through((159, 339, 6.5), (229, 331, 6.78), (142, 277, 7.4))
RELAY = through((105, 418, 3.3), (0, 440, 3.05), (72, 336, 4.1))
ARC = (264, 230, 9.4)


def panel(k, finish, plane, *quads, thick=0.08, bevel=0.012, lift=0.0):
    for quad in quads:
        k.slab(finish, plane, quad, thick, bevel, lift)


def circuit(k, rng, plane, quad, count, lift=0.0, tone="Circuit"):
    """A live board behind the armor: right-angled traces, pads and one bright chip."""
    k.slab("Board black", plane, quad, 0.02, 0, lift)

    def trace(a, b, width, finish):
        (s, t), (p, q) = a, b
        s, p, t, q = min(s, p) - width, max(s, p) + width, min(t, q) - width, max(t, q) + width
        k.slab(finish, plane, patch(quad, max(0, s), max(0, t), min(1, p), min(1, q)), 0.004, 0, lift + 0.006)

    for i in range(count):
        s, t = rng.uniform(0.06, 0.94), rng.uniform(0.04, 0.96)
        p, q = (
            min(0.96, max(0.04, s + rng.uniform(-0.5, 0.5))),
            min(0.96, max(0.04, t + rng.uniform(-0.3, 0.3))),
        )
        finish = tone if i % 3 == 0 else tone + " dim"
        trace((s, t), (p, t), 0.006, finish)
        trace((p, t), (p, q), 0.006, finish)
        if i % 2:
            trace((p - 0.03, q), (p + 0.03, q), 0.012, tone)
    for _ in range(max(1, count // 9)):
        s, t = rng.uniform(0.2, 0.7), rng.uniform(0.15, 0.8)
        k.slab(tone + " dim", plane, patch(quad, s, t, s + 0.2, t + 0.08), 0.01, 0, lift + 0.01)


def recess(k, plane, mouth, depth, finish="Mono dark"):
    """Four walls that run back from an opening. Returns the rear plane."""
    rear = plane.shifted(-depth)
    front, back = [plane.at(*p) for p in mouth], [rear.at(*p) for p in patch(mouth, -0.01, -0.01, 1.01, 1.01)]
    k.loft(
        finish,
        [[a, b, add(b, plane.normal, -0.02), add(a, plane.normal, -0.02)] for a, b in zip(front, back)],
        0,
        True,
    )
    return rear


def pier(k, rng, tone, plane, quad, grooves=2, lift=0.1, seams=3):
    """A cast column with vertical flutes, weld lines and small bolt heads."""
    k.slab(tone, plane, quad, 0.3, 0.012, lift)
    for i in range(grooves):
        s = (i + 1) / (grooves + 1) + rng.uniform(-0.06, 0.06)
        k.slab("Mono dark", plane, patch(quad, s - 0.03, 0.03, s + 0.03, 0.97), 0.012, 0.002, lift + 0.006)
        k.slab("Mono light", plane, patch(quad, s + 0.05, 0.03, s + 0.08, 0.97), 0.02, 0.002, lift + 0.014)
    for _ in range(seams):
        s, t = rng.choice((0.04, 0.52)), rng.uniform(0.08, 0.92)
        k.slab("Mono dark", plane, patch(quad, s, t, s + 0.42, t + 0.012), 0.012, 0.002, lift + 0.01)
        k.slab("Ledge", plane, patch(quad, s, t + 0.014, s + 0.4, t + 0.022), 0.012, 0.002, lift + 0.014)


def bolts(k, plane, spots, lift=0.115, radius=0.013):
    for u, v in spots:
        k.ball("Bolt", plane.at(u, v, lift), radius, 10)


def pool(rng, u, v, a, b, count=72):
    """The soft outline of standing water, in layout pixels."""
    waves = [(n, rng.uniform(0.03, 0.2) / n**0.5, rng.uniform(0, tau)) for n in (2, 3, 4, 5, 7)]
    result = []
    for i in range(count):
        turn = tau * i / count
        r = 1 + sum(size * sin(n * turn + phase) for n, size, phase in waves)
        result.append((u + a * r * cos(turn), v + b * r * sin(turn)))
    return result


def lip(k, plane, path, width=1.0, lift=0.03, tone="Ledge"):
    """The bright worn edge along the top of a plate."""
    bead(k, tone, plane, path, width, lift, 0.04, None)


def plinth(k, tops, feet, gaps, stripes, seed):
    """A flared, rusted skirt in worn warning paint, cut into bolted segments."""
    rng = Random(seed)
    for i, (a, b) in enumerate(zip(tops, tops[1:])):
        p, q = feet[i], feet[i + 1]
        plane = through(a, b, p)
        quad = [a[:2], b[:2], q[:2], p[:2]]
        k.slab("Plinth iron", plane, quad, 0.12, 0.012)
        count = stripes[i]
        for j in range(count):
            s = (j + rng.uniform(0.0, 0.4)) / count
            w = rng.uniform(0.2, 0.55) / count
            lean = 0.12 / count
            bar = [
                inside(quad, s, 0.02),
                inside(quad, s + w, 0.02),
                inside(quad, s + w + lean, 0.98),
                inside(quad, s + lean, 0.98),
            ]
            bar = [(min(max(u, min(c[0] for c in quad)), max(c[0] for c in quad)), v) for u, v in bar]
            k.slab("Plinth ochre", plane, ragged(bar, rng, 7, 0.8), 0.003, 0, 0.004)
        if gaps[i]:
            k.slab("Void", plane, patch(quad, 0.97, 0, 1.03, 1), 0.02, 0, 0.012)


def near_monolith(k):
    """The foreground pillar carries the trade display and the news display."""
    rng = Random(31)
    k.group = "Near core"
    k.slab("Mono dark", NEAR.shifted(-0.34), [(392, 180), (475, 180), (475, 386), (392, 378)], 0.4)
    k.slab("Mono dark", FLANK.shifted(-0.34), [(475, 180), (520, 190), (520, 372), (475, 386)], 0.4)

    k.group = "Near plinth"
    tops = [
        (388, 376, 6.2),
        (460, 386.6, 5.86),
        (475, 389.6, 5.8),
        (485, 386, 5.92),
        (517, 372, 6.38),
        (525, 369, 6.5),
    ]
    feet = [(366, 404), (448, 418.6), (484, 426.4), (508, 415), (541, 397.6), (547, 393)]
    feet = [(u, v, FLOOR.at(u, v)[1]) for u, v in feet]
    plinth(k, tops, feet, (True, False, True, True, False), (5, 2, 2, 4, 1), 7)
    face(k, "Void", ((386, 374, 6.24), (475, 387, 5.84), (526, 367, 6.52), (475, 350, 7.2)), 0.05)

    k.group = "Near piers"
    front = (
        ("Mono steel", [(388, 264), (409, 263.4), (410, 378), (389, 377)], 3),
        ("Mono light", [(409, 263.4), (424, 264.4), (424, 379), (410, 378)], 1),
        ("Mono steel", [(447, 262.6), (461, 262.4), (463, 387), (449, 385)], 2),
        ("Mono steel", [(461, 262.4), (475, 262.6), (475.4, 389), (463, 387)], 2),
    )
    side = (
        ("Mono steel", [(475, 262.6), (490, 264), (488, 385.6), (475.4, 389)], 2),
        ("Mono light", [(503, 263), (510, 264.4), (511, 376), (504, 379)], 1),
        ("Mono steel", [(510, 264.4), (521, 266.4), (524, 370.6), (511, 376)], 2),
    )
    for plane, columns in ((NEAR, front), (FLANK, side)):
        for tone, quad, grooves in columns:
            pier(k, rng, tone, plane, quad, grooves)
    k.slab("Mono steel", NEAR, [(404, 369), (449, 374), (449, 385.6), (404, 379)], 0.2, 0.015, 0.07)
    k.slab("Mono steel", FLANK, [(488, 375), (512, 367.4), (512, 376), (488, 386)], 0.2, 0.015, 0.07)
    # Raised cover plates and their bolts
    panel(
        k,
        "Mono steel",
        NEAR,
        [(464, 291), (474, 291), (474.6, 331), (464.6, 331)],
        [(465, 335), (475, 335), (475.4, 368), (465.6, 368)],
        thick=0.04,
        lift=0.135,
    )
    panel(k, "Mono dark", NEAR, [(460, 272), (463, 272), (463.6, 286), (460.6, 286)], thick=0.02, lift=0.112)
    panel(
        k, "Mono steel", FLANK, [(481, 290), (487, 290.6), (486.6, 356), (480.6, 357)], thick=0.03, lift=0.13
    )
    bolts(k, NEAR, [(473, v) for v in (293.4, 298, 302, 313.6, 321, 332.6)], 0.15)
    bolts(
        k,
        NEAR,
        (
            (463, 288),
            (467, 268.6),
            (395.4, 361),
            (395.4, 366),
            (406, 326),
            (413.6, 326.4),
            (398, 288.4),
            (417, 293),
            (414, 352),
            (414, 358),
        ),
    )
    bolts(k, FLANK, [(484.6, v) for v in (293, 298, 301.6, 313, 320.6)], 0.145)
    bolts(
        k,
        FLANK,
        [(508, v) for v in (291, 295, 299, 304.6, 309)] + [(517.6, v) for v in (292, 295.6, 300, 309)],
    )
    for plane, marks in (
        (NEAR, ((467, 333), (467, 370.6), (411, 319), (389.6, 319.6))),
        (
            FLANK,
            (
                (482, 323),
                (482, 330.6),
                (482, 367),
                (504.6, 319),
                (504.6, 322.6),
                (504.6, 326),
                (513.6, 319.6),
                (513.6, 325),
                (504.6, 358.6),
                (514, 357.6),
            ),
        ),
    ):
        for u, v in marks:
            k.slab(
                "Ledge",
                plane,
                [(u, v), (u + 5.4, v - 0.2), (u + 5.4, v + 1), (u, v + 1.2)],
                0.03,
                0.002,
                0.145,
            )

    k.group = "Near ledges"
    for tone, plane, lift, quad in (
        ("Ledge salmon", NEAR, 0.16, [(388, 264.6), (394, 260.4), (415, 261), (424, 263.4), (409, 263)]),
        (
            "Ledge",
            NEAR,
            0.16,
            [(446.6, 262.8), (458, 259.6), (469, 257.8), (475, 258), (475, 262.6), (466, 261.4)],
        ),
        ("Ledge", FLANK, 0.16, [(475, 258), (485, 259), (490.6, 263.4), (475, 262.4)]),
        ("Ledge", FLANK, 0.16, [(492, 263.8), (502, 260.4), (514, 261.8), (521.6, 266), (509, 263.4)]),
        ("Ledge", NEAR, 0.02, [(426, 308.8), (430, 304.6), (447.6, 305), (447, 308.4), (444, 310)]),
        ("Ledge salmon", NEAR, 0.02, [(427, 350.6), (431, 345.8), (441, 346.4), (441, 351)]),
        ("Ledge", NEAR, 0.13, [(408.6, 367.4), (427, 356), (448.4, 358), (449, 373)]),
        ("Ledge", FLANK, 0.1, [(492, 361), (511, 367), (492.4, 374.4)]),
        ("Ledge dull", FLANK, 0.1, [(492, 330), (504.6, 335.4), (492, 338)]),
        ("Ledge", FLANK, 0.1, [(494, 326.6), (502, 325), (504.6, 328), (494.6, 329.6)]),
    ):
        k.slab(tone, plane, quad, 0.03, 0.004, lift)

    k.group = "Near server bays"
    mouth = [(424, 264), (447, 264), (448, 372), (424, 372)]
    rear = recess(k, NEAR, mouth, 0.2)
    k.slab("Mono dark", rear, patch(mouth, -0.2, -0.05, 1.2, 1.05), 0.05)
    k.slab("Mono steel", NEAR, [(424, 262), (447, 262), (447, 268), (424, 268.6)], 0.15, 0.01, 0.03)
    lip(k, NEAR, [(425, 266), (446, 265.4)], 1.4, 0.05, "Ledge dull")
    board = [(427, 269), (445, 268.4), (445, 300), (427, 300.4)]
    circuit(k, rng, rear, board, 44, 0.09)
    lip(k, NEAR, [(425, 301), (445, 301)], 1.4, 0.05, "Ledge dull")
    k.slab("Mono steel", NEAR, [(424, 302.4), (447, 302.4), (447, 306), (424, 306)], 0.12, 0.01, 0.02)
    k.slab("Board teal", rear, [(431, 313), (441, 313), (441, 333), (430, 333)], 0.02, 0, 0.05)
    circuit(k, rng, rear, [(430, 334), (441, 334), (441, 347), (430, 347)], 5, 0.05, "Teal trace")
    k.slab("Void", NEAR, [(431, 312), (434.6, 312), (429, 340), (425.4, 340)], 0.04, 0.005, -0.03)
    k.slab("Mono dark", NEAR, [(424, 333), (430, 333), (430, 354), (424, 354)], 0.1, 0.01, 0.02)
    k.slab("Mono dark", NEAR, [(441, 312), (447, 312), (447, 356), (441, 352)], 0.1, 0.01, 0.0)
    k.slab("Mono dark", NEAR, [(424, 351), (448, 352), (448, 356.4), (424, 356)], 0.15, 0.01, 0.0)
    # The camera grazes this side, so its boards sit close behind the flutes.
    k.slab("Mono dark", FLANK, [(489, 264), (504, 266), (505, 376), (488, 382)], 0.1, 0, 0.05)
    lip(k, FLANK, [(491, 268), (503, 269.4)], 1.4, 0.09, "Ledge dull")
    circuit(k, rng, FLANK, [(493, 272), (502, 272.4), (502.6, 325), (494, 326)], 40, 0.07)
    circuit(k, rng, FLANK, [(493, 339), (504, 337), (504, 357), (494, 359)], 8, 0.07, "Teal trace")
    k.slab("Mono steel", FLANK, [(491, 359), (505, 356.4), (505, 360), (491, 362)], 0.05, 0.006, 0.08)

    k.group = "Trade display"
    outer = [(402, 199), (460, 188.6), (460, 256), (402, 258)]
    mouth = [(408, 201.6), (456, 195), (457, 251), (406, 254)]
    k.frame("Mono steel", NEAR, outer, mouth, 0.14, 0.012, 0.03)
    rear = recess(k, NEAR, mouth, 0.1, "Mono dark")
    k.slab("Oil black", rear, patch(mouth, -0.05, -0.05, 1.05, 1.05), 0.04, 0, -0.02)
    glass = SCREENS["Contracts"]
    k.frame("Charred", rear, patch(glass, -0.06, -0.05, 1.05, 1.03), glass, 0.04, 0.006, 0.03)
    k.slab("Screen", rear, glass, 0.012, 0, 0.012)
    k.slab("Hull light", rear, [(412, 201), (454.6, 196), (454.8, 197.2), (412, 202.2)], 0.02, 0.003, 0.035)
    k.slab("Hull light", rear, [(454.4, 197), (455.4, 197), (455.6, 246), (454.8, 246)], 0.02, 0.003, 0.035)
    k.slab(
        "Ledge salmon",
        NEAR,
        [(405, 254), (412, 250.6), (456, 249.6), (456.6, 252.6), (446, 253.6)],
        0.05,
        0.006,
        0.05,
    )
    k.slab(
        "Ledge",
        NEAR,
        [(409, 257), (430, 256), (452, 255.4), (452, 258.6), (430, 260), (407, 260)],
        0.05,
        0.006,
        0.06,
    )
    pier(k, rng, "Mono steel", NEAR, [(387, 196), (402, 194), (402, 262), (387, 262)], 1, 0.09, 1)
    pier(k, rng, "Mono light", NEAR, [(460, 176), (475, 174.6), (475, 258), (460, 257.6)], 1, 0.09, 1)
    k.slab("Mono steel", NEAR, [(384, 188), (460, 178), (460, 188), (384, 198)], 0.2, 0.012, 0.05)
    pier(k, rng, "Mono rust", FLANK, [(475, 174.6), (500, 184), (500, 258), (475, 258)], 3, 0.09, 1)
    pier(k, rng, "Mono light", FLANK, [(500, 184), (509, 188), (508.6, 257), (501, 258)], 1, 0.12, 1)
    k.slab("Mono steel", FLANK, [(508, 188), (524, 194), (521, 259), (508, 257)], 0.2, 0.012, 0.07)
    lip(k, NEAR, [(461, 176.6), (469, 175.2), (475, 174.8)], 1.1, 0.13)
    lip(k, FLANK, [(475, 175), (491, 182)], 1.1, 0.13)
    lip(k, NEAR, [(463, 188), (475, 186.8)], 1.0, 0.14)
    lip(k, FLANK, [(475, 187), (488, 192.6)], 1.0, 0.14)
    lip(k, FLANK, [(502, 188), (522, 194.4)], 1.0, 0.14, "Ledge dull")
    lip(k, FLANK, [(506, 199), (522, 203)], 1.0, 0.13, "Ledge dull")
    lip(k, NEAR, [(382, 188.4), (390, 187)], 1.4, 0.1)
    lip(k, NEAR, [(387, 197.6), (392, 197)], 1.4, 0.12)
    bolts(k, NEAR, ((391, 215), (391, 229.6), (470, 206), (471, 249)))
    k.slab("Ledge", NEAR, [(467, 206), (472, 206), (472, 208.4), (467, 208.4)], 0.02, 0.003, 0.115)

    k.group = "Lower collar"
    front = upright(point(369, 152, 5.9), point(498, 135, 5.2))
    side = upright(point(498, 135, 5.2), point(546, 162, 6.2))
    k.slab("Mono rust", front, [(369, 152), (430, 144), (430, 160), (369, 170)], 0.35, 0.02, 0.01)
    k.slab("Mono light", front, [(430, 144), (459, 139.4), (462, 156), (430, 160)], 0.35, 0.02, 0.01)
    k.slab("Mono dark", front, [(459, 138), (490, 137), (490, 160), (459, 158)], 0.3, 0.01, -0.06)
    k.slab("Mono steel", front, [(465, 138.4), (482, 134.4), (483, 156), (467, 158.4)], 0.2, 0.015, 0.03)
    k.slab("Mono light", front, [(489, 137), (498, 135), (498, 156), (490, 158)], 0.3, 0.015, 0.02)
    k.slab("Mono rust", side, [(498, 135), (546, 162), (547, 179), (498, 156)], 0.35, 0.02, 0.01)
    k.slab("Mono steel", side, [(538, 158), (546, 162.4), (547, 179), (538, 174.6)], 0.05, 0.01, 0.03)
    lip(k, front, [(369, 152), (404, 146), (459, 134.6)], 1.2, 0.03)
    lip(k, front, [(465.6, 138), (482, 134)], 1.8, 0.05)
    lip(k, front, [(488, 137.6), (498, 135)], 1.2, 0.04)
    lip(k, side, [(498, 135), (546, 161.6)], 0.8, 0.02, "Ledge dull")
    for quad in (
        [(441, 156), (448, 154.6), (448, 155.8), (441, 157.2)],
        [(390, 160.4), (394.4, 160), (394.4, 161.2), (390, 161.6)],
        [(495, 149), (499, 149), (499, 150.6), (495, 150.6)],
    ):
        k.slab("Ledge", front, quad, 0.02, 0.002, 0.03)
    face(k, "Mono steel", ((361, 158, 6.1), (369, 156, 5.95), (369, 171, 5.95), (361, 172, 6.1)), 0.3, 0.01)
    face(
        k, "Ledge", ((361, 157.6, 6.08), (368, 156, 5.94), (368, 157.4, 5.94), (361, 159, 6.08)), 0.03, 0.004
    )
    under = (
        (364, 172, 6.0),
        (430, 160, 5.52),
        (498, 156.6, 5.2),
        (471, 175, 5.66),
        (440, 181, 5.86),
        (385, 188, 6.12),
    )
    face(k, "Mono under", under, 0.1, 0.01)
    face(k, "Mono under", ((498, 156.6, 5.2), (547, 179, 6.18), (523, 196, 6.3), (471, 175, 5.66)), 0.1, 0.01)
    face(
        k,
        "Mono steel",
        ((370, 173, 5.9), (393, 168, 5.72), (404, 185, 5.98), (384, 188, 6.08)),
        0.04,
        0.012,
        0.03,
    )
    face(
        k,
        "Mono steel",
        ((432, 162, 5.5), (459, 157, 5.32), (470, 174, 5.62), (443, 179, 5.8)),
        0.04,
        0.012,
        0.03,
    )
    face(
        k,
        "Mono steel",
        ((404, 158, 5.7), (430, 151, 5.5), (430, 161, 5.5), (408, 165, 5.68)),
        0.06,
        0.012,
        0.0,
    )

    k.group = "Upper neck"
    k.slab("Mono rust", NEAR.shifted(0.1), [(396, 130), (475, 114.4), (475, 140), (396, 150)], 0.4, 0.015)
    k.slab("Mono rust", FLANK.shifted(0.1), [(475, 114.4), (502, 134), (502, 144), (475, 140)], 0.4, 0.015)
    lip(k, NEAR, [(396, 131), (466, 116), (475, 114.6)], 1.2, 0.13)
    k.slab("Ledge", NEAR, [(465, 128), (469, 127.6), (469, 129), (465, 129.4)], 0.03, 0.004, 0.14)
    lip(k, NEAR, [(404, 141), (440, 135), (470, 129)], 0.8, 0.11, "Mono dark")
    lip(k, NEAR, [(438, 135.8), (444, 135)], 1.0, 0.125, "Ledge dull")
    bolts(k, NEAR, ((422.6, 131), (436, 126)))

    k.group = "News hood"
    front = upright(point(370, 92, 5.7), point(484, 58, 5.0))
    side = upright(point(484, 58, 5.0), point(538, 100, 6.1))
    k.slab("Mono rust", front, [(370, 92), (425, 76), (425, 90), (370, 106)], 0.3, 0.015)
    k.slab("Mono light", front, [(425, 76), (484, 58), (484, 74), (425, 90)], 0.3, 0.015)
    k.slab("Mono rust", side, [(484, 58), (538, 100), (538, 118), (484, 74)], 0.3, 0.015)
    lip(k, front, [(370, 92), (398, 83)], 1.0, 0.02)
    lip(k, front, [(430, 74), (484, 58)], 1.0, 0.02)
    lip(k, front, [(400, 95.4), (440, 84.6), (484, 73)], 1.0, 0.04, "Ledge dull")
    lip(k, side, [(484, 75), (538, 117)], 0.9, 0.03, "Plinth ochre")
    deep = through((370, 106, 5.72), (484, 75, 5.02), (406, 130, 6.02))
    glass = SCREENS["News"]
    outer = [(370, 106), (484, 75), (468, 114), (398, 130)]
    mouth = [(402, 97), (440, 86.6), (448, 109.4), (404, 119.6)]
    k.slab("Mono under", deep, [(370, 106), (402, 97.4), (404, 129), (382, 130.6), (371, 118)], 0.15, 0.012)
    k.slab(
        "Mono under",
        deep,
        [(439, 87.4), (484, 75), (477, 110), (468, 114), (450, 118), (447, 109)],
        0.15,
        0.012,
    )
    k.slab("Mono steel", deep, [(404, 118.6), (447, 108.6), (468, 114), (404, 129.4)], 0.15, 0.012)
    k.slab("Oil black", deep.shifted(-0.1), patch(outer, 0.1, -0.05, 0.9, 1.0), 0.04, 0, -0.02)
    rear = recess(k, deep, mouth, 0.08)
    k.slab("Screen", rear, glass, 0.012, 0, 0.012)
    k.frame("Charred", rear, patch(glass, -0.07, -0.08, 1.04, 1.05), glass, 0.03, 0.004, 0.02)
    lip(k, deep, [(405.6, 118.8), (446, 108.8)], 1.4, 0.03)
    face(k, "Mono under", ((484, 75, 5.02), (538, 118, 6.12), (520, 134, 6.2), (477, 110, 5.62)), 0.12, 0.012)
    face(k, "Mono steel", ((477, 110, 5.6), (520, 134, 6.18), (503, 138, 6.2), (468, 114, 5.74)), 0.12, 0.012)

    k.group = "Roof hoist"
    face(
        k,
        "Hoist olive",
        ((379, 57, 6.0), (418, 45, 5.7), (418, 56, 5.7), (385, 66, 5.95), (379, 67, 6.0)),
        0.1,
        0.012,
    )
    face(k, "Hoist olive", ((418, 45, 5.7), (427, 40, 5.6), (428, 51, 5.6), (418, 55, 5.7)), 0.1, 0.012)
    face(k, "Hoist dark", ((427, 40, 5.6), (438, 53, 6.0), (439, 68, 6.0), (428, 51, 5.6)), 0.1, 0.012)
    face(k, "Hoist dark", ((379, 67, 6.0), (386, 65, 5.95), (400, 80, 6.2), (398, 84, 6.25)), 0.1, 0.012)
    face(k, "Hoist olive", ((407, 60, 5.8), (418, 56, 5.72), (431, 75, 5.95), (414, 79, 6.1)), 0.1, 0.012)
    face(k, "Hoist olive", ((420, 54, 5.68), (428, 51, 5.6), (439, 68, 5.9), (432, 74, 5.95)), 0.1, 0.012)
    face(k, "Glass", ((390, 66, 5.98), (408, 60, 5.84), (416, 78, 6.1), (400, 82, 6.2)), 0.04)
    rod(
        k,
        "Rail steel",
        [(405, 66, 5.7), (404, 76, 5.7), (406.6, 78.4, 5.7), (409, 76, 5.7), (409, 66, 5.7)],
        0.012,
    )
    for sights in (
        ((370, 79, 5.8), (396, 72, 5.7), (396, 77, 5.7), (370, 84, 5.8)),
        ((439, 56, 5.45), (463, 49, 5.3), (463, 54, 5.3), (439, 62, 5.45)),
        ((365, 76, 5.72), (370, 74, 5.7), (368, 91, 5.7), (365, 92, 5.72)),
        ((462, 44, 5.0), (469, 41, 4.98), (466, 61, 4.98), (464, 62, 5.0)),
    ):
        face(k, "Hoist olive", sights, 0.08, 0.01)
    face(k, "Rust brown", ((469, 48, 5.05), (478, 56, 5.1), (474, 58, 5.1), (469, 53, 5.05)), 0.06, 0.01)
    k.tube("Plinth ochre", [point(461, 63.6, 4.9), point(469, 67.6, 4.86)], 0.034, 16)
    k.tube("Plinth ochre", [point(361, 96, 5.6), point(367, 98, 5.6)], 0.034, 16)
    face(k, "Plinth ochre", ((464, 68, 4.9), (466, 68, 4.9), (468, 89, 5.0), (466.6, 89, 5.0)), 0.02)
    face(k, "Mono rust", ((484, 45, 5.6), (514, 36, 5.8), (516, 51, 5.8), (486, 62, 5.6)), 0.3, 0.02)
    face(k, "Mono under", ((482, 28, 6.0), (506, 24, 6.0), (514, 37, 5.85), (483, 47, 5.65)), 0.2, 0.02)
    face(
        k,
        "Mono steel",
        ((494, 69, 5.9), (509, 63, 5.95), (525, 72, 6.2), (525, 90, 6.2), (512, 88, 6.0)),
        0.3,
        0.02,
    )
    face(k, "Mono dark", ((502, 72, 5.86), (508, 73, 5.88), (514, 80, 5.96), (512, 84, 5.98)), 0.04, 0.01)


def far_monolith(k):
    """The rear pillar carries the pilot display and an open server rack."""
    rng = Random(44)
    k.group = "Far core"
    k.slab("Mono dark", FAR.shifted(-0.3), [(279, 195), (318, 192), (318, 340), (279, 336)], 0.3)
    k.slab("Mono dark", REAR.shifted(-0.5), [(318, 192), (392, 200), (392, 335), (318, 340)], 0.3)
    k.group = "Far plinth"
    k.slab("Plinth iron", FAR, [(275, 333), (318, 336), (318, 349), (275, 344)], 0.3, 0.012, 0.05)
    k.slab("Plinth iron", REAR, [(318, 336), (392, 325), (392, 340.6), (318, 349)], 0.3, 0.012, 0.05)
    k.stripes(
        "Plinth ochre",
        FAR,
        [(275, 333.4), (318, 336.4), (318, 348), (275, 343)],
        11,
        0.4,
        (1, -0.5),
        0.054,
        0.2,
    )
    k.stripes(
        "Plinth ochre",
        REAR,
        [(318, 336.4), (392, 325.4), (392, 340), (318, 348)],
        14,
        0.4,
        (1, -0.7),
        0.054,
        0.3,
    )

    k.group = "Far lower bays"
    pier(k, rng, "Mono dark", FAR, [(276, 286), (285.4, 285.4), (285.4, 333), (276, 332.4)], 1, 0.08, 1)
    pier(k, rng, "Mono light", FAR, [(285.4, 285), (295, 284), (295, 331), (285.4, 331.4)], 1, 0.11, 1)
    pier(k, rng, "Mono steel", FAR, [(307, 286), (318, 286), (318, 336), (307, 334.6)], 1, 0.1, 1)
    k.slab("Mono steel", FAR, [(279, 256), (318, 254), (318, 267), (279, 267)], 0.2, 0.015, 0.04)
    k.slab("Mono steel", FAR, [(279, 267), (290, 267), (290, 285), (279, 285)], 0.2, 0.012, 0.02)
    k.slab("Mono steel", FAR, [(290, 278.6), (318, 278), (318, 287), (290, 287)], 0.2, 0.012, 0.03)
    k.slab("Mono steel", FAR, [(314.4, 266), (318, 266), (318, 280), (314.4, 280)], 0.2, 0.01, 0.03)
    circuit(k, rng, FAR.shifted(-0.08), [(290, 267.4), (314.6, 266.6), (314.6, 278), (290, 278.6)], 20)
    for quad in (
        [(276, 286.6), (284, 283.6), (295, 282.8), (294, 284.6), (286, 286.4)],
        [(307, 283.6), (318, 283.6), (318, 286.8), (307, 286.8)],
    ):
        k.slab("Ledge", FAR, quad, 0.04, 0.004, 0.14)
    k.slab("Ledge", REAR, [(318, 283.6), (326, 283.8), (333.6, 286.6), (318, 286.8)], 0.04, 0.004, 0.12)
    k.slab("Oil black", FAR, [(295, 290), (307, 290), (307, 330), (295, 330)], 0.05, 0, -0.06)
    k.slab("Ledge", FAR, [(296, 290.6), (306, 290.4), (306, 292.4), (296, 292.8)], 0.06, 0.004, 0.06)
    k.slab("Mono dark", FAR, [(297, 294), (304, 294), (304, 329), (297, 329)], 0.05, 0.01, 0.0)
    circuit(k, rng, FAR, [(298, 297), (303, 297), (303, 301), (298, 301)], 5, 0.01)
    for v in (307, 311, 315):
        k.slab("Mono light", FAR, [(298, v), (302, v), (302, v + 1), (298, v + 1)], 0.02, 0.002, 0.02)
    k.slab("Mono light", FAR, [(304.4, 296), (306.6, 296), (306.6, 330), (304.4, 330)], 0.04, 0.006, 0.05)
    k.slab("Ledge", FAR, [(286, 332), (293, 329), (307, 329), (307, 334.6)], 0.05, 0.004, 0.1)

    k.slab("Mono steel", REAR, [(318, 258), (340, 258), (340, 332), (318, 336)], 0.3, 0.015, 0.06)
    for quad in (
        [(327, 262), (331, 262), (330, 284), (323, 284)],
        [(320, 324), (339, 321), (339, 322), (320, 325.4)],
        [(328, 310), (334, 310), (334, 311), (328, 311)],
    ):
        k.slab("Mono dark", REAR, quad, 0.02, 0.003, 0.066)
    bolts(k, REAR, ((319.6, 325), (319.6, 333.6), (320.6, 292)), 0.08, 0.018)
    k.group = "Far server rack"
    rack = REAR.shifted(-0.42)
    k.slab("Mono under", rack, [(338, 254), (392, 254), (392, 330), (338, 330)], 0.05, 0, -0.05)
    circuit(k, rng, rack, [(339, 270), (345, 270), (345, 309), (339, 309)], 12, 0.02)
    circuit(k, rng, rack, [(340, 257), (349, 257), (344, 268), (340, 268)], 5, 0.02)
    k.slab(
        "Case white", REAR.shifted(-0.3), [(345, 266), (353.4, 262), (354, 309), (346, 310)], 0.12, 0.03, 0.02
    )
    for v in (285, 288, 291, 294, 297):
        k.slab(
            "Mono dark",
            REAR.shifted(-0.28),
            [(348.6, v), (352, v - 0.3), (352, v + 1), (349, v + 1.2)],
            0.02,
            0.002,
            0.008,
        )
    k.slab("Board green", rack, [(361, 270), (374, 270), (374, 307), (361, 307)], 0.03, 0, 0.03)
    circuit_quad = [(361.6, 282), (373, 282), (373, 306), (361.6, 306)]
    for j in range(8):
        for i in range(5):
            if rng.random() < 0.62:
                s, t = (i + 0.15) / 5, (j + 0.2) / 8
                tone = rng.choice(("Circuit", "Circuit dim", "Board black", "Board teal"))
                k.slab(
                    tone,
                    rack,
                    patch(circuit_quad, s, t, s + rng.uniform(0.08, 0.16), t + 0.07),
                    0.01,
                    0,
                    0.04,
                )
    k.slab("Board black", rack, [(367.6, 270), (370.6, 270), (370.6, 305), (367.6, 305)], 0.02, 0, 0.044)
    for i in range(9):
        k.slab(
            "Hull light",
            rack,
            [
                (369.4, 272 + i * 3.6),
                (371.4, 272 + i * 3.6),
                (371.4, 273.6 + i * 3.6),
                (369.4, 273.6 + i * 3.6),
            ],
            0.01,
            0.002,
            0.05,
        )
    k.slab("Rack tan", rack, [(374, 270), (387, 270), (387, 307), (374, 307)], 0.05, 0.01, 0.06)
    lip(k, rack, [(374, 270), (385, 270)], 1.2, 0.08, "Ledge salmon")
    floor = (
        (340, 309, 9.1),
        (350, 309, 9.1),
        (392, 308, 9.4),
        (392, 322.6, 8.75),
        (354, 325, 8.5),
        (340, 328, 8.4),
    )
    face(k, "Ledge dull", floor, 0.05, 0.01)
    k.slab("Mono steel", REAR, [(340, 328), (392, 322.6), (392, 329), (340, 334)], 0.2, 0.012, 0.04)
    pier(k, rng, "Mono steel", REAR, [(353.6, 254), (361, 254), (361, 326), (353.6, 326.6)], 1, 0.05, 1)
    face(k, "Mono light", ((372, 262, 9.0), (381, 254, 8.95), (383, 262, 8.95), (374, 270, 9.0)), 0.05, 0.01)

    k.group = "Pilot display"
    outer, mouth = (
        [(284, 204), (318, 201), (318, 256), (284, 257)],
        [(287, 207), (315.6, 204.6), (315.6, 246), (288, 249)],
    )
    k.frame("Mono steel", FAR, outer, mouth, 0.14, 0.012, 0.05)
    rear = recess(k, FAR, mouth, 0.08)
    k.slab("Oil black", rear, patch(mouth, -0.05, -0.05, 1.05, 1.05), 0.04, 0, -0.02)
    glass = SCREENS["Pilot"]
    k.frame("Charred", rear, patch(glass, -0.1, -0.04, 1.05, 1.03), glass, 0.03, 0.005, 0.03)
    k.slab("Screen", rear, glass, 0.012, 0, 0.012)
    k.slab(
        "Mono light",
        FAR,
        [(287, 248), (293, 245.4), (315, 243.8), (315, 245.8), (292, 248)],
        0.03,
        0.004,
        0.02,
    )
    k.slab("Ledge", FAR, [(279, 256), (285.6, 250), (315, 248.6), (315, 254)], 0.05, 0.008, 0.1)
    pier(k, rng, "Mono light", FAR, [(276.6, 207), (285, 206), (285, 250), (279, 255)], 1, 0.08, 1)

    k.group = "Far flank"
    k.slab("Mono light", REAR, [(318, 203), (340, 207), (340, 258), (318, 258)], 0.3, 0.015, 0.1)
    for v in (214.6, 217.4, 220):
        k.slab(
            "Ledge dull",
            REAR,
            [(334 - (v > 219) * 3, v), (340, v), (340, v + 0.8), (334 - (v > 219) * 3, v + 0.8)],
            0.02,
            0.002,
            0.11,
        )
    bolts(k, REAR, ((326, 246), (324, 256)), 0.115, 0.018)
    k.slab("Mono dark", REAR, [(340, 200), (392, 200), (392, 256), (340, 256)], 0.1, 0, -0.1)
    k.slab("Slate paint", REAR, [(340, 204), (384, 206), (384, 222), (340, 222)], 0.06, 0.01, -0.03)
    k.stripes(
        "Plinth ochre", REAR, [(340, 204), (384, 206), (384, 222), (340, 222)], 32, 0.4, (1, 0.7), -0.024, 0.4
    )
    for tone, quad in (
        ("Mono light", [(340, 226), (349, 218), (349, 250), (340, 250)]),
        ("Mono steel", [(349, 214), (361, 210), (361, 256), (349, 256)]),
        ("Mono light", [(361, 214), (372, 210), (372, 252), (361, 254)]),
        ("Mono steel", [(372, 222), (387, 212), (387, 256), (372, 253)]),
    ):
        pier(k, rng, tone, REAR, quad, 1, 0.04, 1)
    for quad in (
        [(340, 247), (346, 247), (349, 250.6), (340, 250.6)],
        [(371, 250), (379, 250), (379, 252.6), (371, 252.6)],
    ):
        k.slab("Ledge", REAR, quad, 0.03, 0.004, 0.08)
    k.slab("Mono steel", REAR, [(340, 253), (392, 253), (392, 258), (340, 258)], 0.2, 0.012, 0.0)
    k.tube("Plinth ochre", [REAR.at(370, 198, 0.2), REAR.at(370, 216, 0.2)], 0.045, 16)
    k.ball("Ledge salmon", REAR.at(370, 198, 0.2), 0.052, 16)

    k.group = "Far collar"
    front = upright(point(265, 168, 8.7), point(315, 158, 7.9))
    side = upright(point(328, 158, 7.95), point(390, 174, 8.8))
    k.slab("Mono rust", front, [(265, 168), (313, 159), (313, 180), (265, 188)], 0.4, 0.02)
    k.slab("Mono dark", front, [(311, 159), (332, 158), (332, 181), (311, 181)], 0.3, 0.01, -0.12)
    k.slab("Void", front, [(322, 161), (325.6, 161), (325, 179), (321.6, 179)], 0.02, 0, -0.11)
    face(k, "Mono light", ((325, 160, 7.95), (330, 159, 7.95), (329, 180, 7.95), (325, 180, 7.95)), 0.1, 0.01)
    k.slab("Mono rust", side, [(329, 159), (392, 175), (392, 196), (329, 180)], 0.4, 0.02)
    lip(k, front, [(265, 168), (313, 159)], 0.9, 0.02, "Ledge dull")
    lip(k, side, [(329, 159), (392, 175)], 0.9, 0.02, "Ledge dull")
    face(k, "Mono under", ((265, 188, 8.7), (313, 180, 7.95), (318, 196, 8.2), (274, 204, 8.6)), 0.1, 0.012)
    face(
        k,
        "Mono steel",
        ((273, 190, 8.55), (302, 183.6, 8.05), (309, 187, 8.05), (281, 193, 8.45)),
        0.04,
        0.012,
        0.03,
    )
    face(
        k,
        "Mono rust",
        (
            (313, 180, 7.95),
            (329, 180, 7.95),
            (392, 196, 8.8),
            (392, 204, 8.9),
            (342, 200, 8.4),
            (318, 195, 8.2),
        ),
        0.1,
        0.012,
    )
    k.slab("Mono steel", FAR, [(273, 201), (318, 195), (318, 203), (276, 207)], 0.2, 0.012, 0.12)
    k.slab("Mono steel", REAR, [(318, 195), (342, 200), (342, 207), (318, 203)], 0.2, 0.012, 0.14)
    lip(k, REAR, [(318, 194.4), (341, 198.6)], 1.0, 0.16)
    lip(k, REAR, [(318, 202), (340, 206)], 0.9, 0.16, "Ledge dull")
    lip(k, FAR, [(313, 195), (318, 194.4)], 1.0, 0.14)


def gate(k):
    """The tall hangar door stands behind the ladders in green light."""
    k.group = "Berth wall"
    k.slab("Dock soot", BACK, [(-260, 60), (330, 60), (330, 318), (-260, 318)], 0.2, 0, -0.05)
    k.slab("Dock wall", GATE, [(-240, 130), (36, 160), (46, 208), (48, 336), (-240, 336)], 0.2, 0.03, -0.02)
    k.slab("Dock wall", GATE, [(34, 188), (68, 197), (60, 204), (48, 210), (36, 210)], 0.1, 0.02, 0.06)
    k.slab("Dock dark", GATE, [(36, 212), (40, 212), (40, 320), (36, 320)], 0.04, 0.008, 0.02)
    for u in (-24, -96, -170):
        k.slab("Dock dark", GATE, [(u, 150), (u + 22, 152), (u + 22, 336), (u, 336)], 0.2, 0.03, 0.12)
    k.slab("Rack tan", GATE, [(0, 312), (44, 315), (46, 326), (0, 338)], 0.1, 0.03, 0.2)
    k.slab("Gate olive", GATE, [(92, 160), (145, 160), (145, 200), (98, 202)], 0.1, 0.02, 0.05)
    k.slab("Dock dark", GATE, [(94, 172), (106, 169), (100, 202), (90, 200)], 0.1, 0.02, 0.12)
    k.group = "Gate frame"
    k.slab("Gate sand", GATE, [(47, 211), (52, 210), (50, 336), (43, 336)], 0.2, 0.02, 0.16)
    k.slab("Gate sand", GATE, [(48, 211), (60, 204), (62, 212), (52, 234), (49, 240)], 0.1, 0.012, 0.13)
    k.slab("Gate sand", GATE, [(60, 204), (166, 213), (168, 223), (155, 219), (66, 210.6)], 0.15, 0.012, 0.14)
    k.slab(
        "Gate sand",
        GATE,
        [(158, 219), (168, 216), (174, 224), (176, 312), (170, 312), (166, 232)],
        0.15,
        0.012,
        0.14,
    )
    k.slab(
        "Oil black",
        GATE,
        [(60, 202.4), (68, 198), (100, 201.4), (166, 210), (166, 214), (60, 205)],
        0.1,
        0.01,
        0.17,
    )
    k.group = "Gate leaves"
    k.slab("Gate slate", GATE, [(50, 210), (170, 214), (170, 318), (50, 318)], 0.1, 0, -0.02)
    leaves = (
        ("Gate green", [(66, 212), (155, 220.4), (161, 227), (90, 220.6), (56, 218)]),
        ("Gate green", [(56, 219), (90, 221), (161, 228), (163, 239), (156, 237.4), (64, 231), (52, 238)]),
        ("Gate green", [(64, 232.6), (156, 238.6), (156, 254.6), (64, 250.6)]),
        ("Gate brown", [(52, 239), (63, 232), (63, 250), (74, 260), (76, 272), (50, 272)]),
        ("Gate brown", [(157, 239), (163, 246), (163, 300), (146, 300), (146, 256)]),
        (
            "Gate slate",
            [(50, 273), (76, 273), (98, 279), (110, 288), (122, 279), (145, 272), (145, 296), (50, 296)],
        ),
    )
    for tone, quad in leaves:
        k.slab(tone, GATE, quad, 0.06, 0.012, 0.03)
    # One pale chevron spans the leaves, with its point under the joint.
    k.slab(
        "Gate sand",
        GATE,
        [(63, 251), (145, 254.6), (145, 259), (118, 278), (101, 278), (76, 264)],
        0.02,
        0.004,
        0.06,
    )
    k.slab("Gate sand", GATE, [(102, 279.4), (119, 279.4), (110, 286.6)], 0.02, 0.004, 0.05)
    for quad in (
        [(88, 253), (96, 253), (116, 277), (109, 277)],
        [(100, 253.4), (104, 253.6), (122, 274), (119, 276)],
    ):
        k.slab("Gate green", GATE, quad, 0.004, 0, 0.064)
    for a, b in (
        ((62, 231.4), (156, 237.4)),
        ((64, 210.6), (156, 219)),
        ((50, 272), (76, 272)),
        ((98, 278.6), (122, 278.6)),
    ):
        k.slab("Void", GATE, [a, b, add(b, (0, 1)), add(a, (0, 1))], 0.01, 0, 0.055)
    for v in (266, 281, 285):
        k.slab("Gate brown", GATE, [(60, v), (72, v), (71, v + 1.4), (61, v + 1.4)], 0.04, 0.006, 0.06)
    k.slab("Gate brown", GATE, [(66, 235), (69, 235), (69, 246), (66, 246)], 0.03, 0.006, 0.05)
    k.group = "Gate sill"
    sill = [(48, 294), (122, 294), (122, 307), (60, 309), (48, 300)]
    k.slab("Oil black", GATE, sill, 0.2, 0.01, 0.2)
    k.slab("Oil black", GATE, [(48, 284), (54, 288), (62, 308), (48, 300)], 0.1, 0.01, 0.23)
    for u in (62, 73, 85, 96, 104, 115, 126):
        k.slab("Hazard rust", GATE, [(u, 296), (u + 4.6, 296), (u + 7, 307), (u + 2, 307)], 0.004, 0, 0.205)
    k.slab("Hazard rust", GATE, [(49.6, 286), (53, 289), (60, 306), (56, 304)], 0.004, 0, 0.234)
    k.slab("Gate slate", GATE, [(48, 301), (60, 310), (124, 308), (124, 330), (48, 330)], 0.2, 0.02, 0.16)
    k.group = "Gate lamp"
    k.slab("Unit dark", GATE, [(104, 189), (150, 192), (150, 197), (104, 194)], 0.3, 0.03, 0.42)
    k.slab("Gate strip", GATE, [(107, 194), (129, 195.6), (129, 201), (107, 199.4)], 0.08, 0.02, 0.36)
    k.slab("Gate strip dim", GATE, [(140, 199.4), (148, 200.4), (148, 204.6), (140, 203.6)], 0.08, 0.02, 0.36)

    k.group = "Service racks"
    for u, w, tone in (
        (146, 5, "Mono light"),
        (152, 9, "Gate slate"),
        (164, 4, "Gate olive"),
        (167.4, 3.4, "Mono light"),
        (173, 13, "Dock dark"),
        (186.6, 3.4, "Mono light"),
        (191, 8, "Dock dark"),
        (200, 6, "Mono steel"),
    ):
        k.slab(tone, facing(9.6), [(u, 206), (u + w, 206), (u + w, 300), (u, 300)], 0.2, 0.02)
    k.slab(
        "Mono dark",
        facing(9.4),
        [(172, 210), (182, 222), (188, 225), (187, 243), (176, 242), (172, 225)],
        0.2,
        0.02,
    )
    k.slab("Mono steel", facing(9.5), [(166, 204), (200, 206), (200, 222), (184, 222), (174, 212)], 0.2, 0.02)
    rod(k, "Rail steel", [(133, 240.6, 7.3), (170, 242, 7.3), (205, 244.6, 7.3)], 0.022)
    for u, v in ((148, 241), (168, 242), (187.6, 243.4)):
        rod(k, "Rail steel", [(u, v, 7.32), (u, 285, 7.32)], 0.02)


def berth(k):
    """Back wall machinery, the exit and the starboard wall."""
    rng = Random(8)
    k.group = "Back wall"
    k.slab("Dock soot", BACK, [(200, 100), (560, 100), (560, 318), (200, 318)], 0.1, 0, 0.0)
    face(
        k,
        "Dock dark",
        (
            (206, 176, 10.2),
            (240, 178, 10.2),
            (262, 188, 10.2),
            (270, 200, 10.2),
            (262, 206, 10.2),
            (230, 207, 10.2),
            (206, 203, 10.2),
        ),
        0.2,
        0.03,
    )
    k.tube("Violet dull", [point(206, 186, 10.0), point(240, 191, 10.0), point(263, 195.4, 10.0)], 0.02, 8)
    k.tube("Mono steel", [point(206, 189.6, 10.0), point(240, 195, 10.0), point(262, 199, 10.0)], 0.03, 8)
    k.slab("Dock dark", BACK, [(232, 214), (262, 208), (262, 318), (232, 318)], 0.2, 0.03, 0.15)
    k.group = "Pump stand"
    for u, v, w, h in (
        (235, 246, 14, 3),
        (234, 279, 20, 4),
        (238, 286, 15, 3),
        (236, 299, 12, 4),
        (233, 304, 8, 3),
    ):
        k.slab("Mono steel", facing(9.8), [(u, v), (u + w, v), (u + w, v + h), (u, v + h)], 0.2, 0.02)
    for u, a, b, r in ((237, 246, 312, 0.05), (246, 288, 316, 0.06), (250.6, 260, 280, 0.03)):
        k.tube("Mono steel", [point(u, a, 9.8), point(u, b, 9.8)], r, 12)
    k.ball("Mono light", point(249.6, 258.6, 9.75), 0.05, 14)
    k.ring("Mono steel", point(241, 296, 9.7), 0.14, 0.09, 0.05, "y", 0.01, 24)
    rod(k, "Rail steel", [(253, 280, 9.7), (256, 286, 9.7), (255, 292, 9.7)], 0.02)
    k.group = "Arc lamp"
    u, v, d = ARC
    k.ball("Arc lamp", point(u, v, d), 0.052, 20)
    k.ball("Arc lamp", point(u + 8, v, d + 0.1), 0.026, 16)
    k.slab("Mono dark", facing(d + 0.1), [(270, 223), (277, 221), (277, 228), (270, 228)], 0.1, 0.02)
    rod(
        k,
        "Wire light",
        [(*p, d - 0.1) for p in curve([(268, 236), (268, 250), (266.6, 262), (264, 268.6)], 6)],
        0.012,
    )
    rod(
        k,
        "Wire steel",
        [(*p, d - 0.1) for p in curve([(269, 230), (270, 238), (274, 238), (275.6, 230)], 6)],
        0.012,
    )
    for u, v in ((267, 237), (272, 244), (271, 252), (272, 268.6)):
        k.ball("Lantern gold", point(u, v, d - 0.05), 0.022, 12)
    k.group = "Feed tank"
    face(
        k,
        "Rack tan",
        (
            (262, 280, 9.3),
            (272, 262, 9.3),
            (280, 260, 9.3),
            (277, 272, 9.3),
            (272, 282, 9.3),
            (272, 318, 9.3),
            (262, 317, 9.3),
        ),
        0.3,
        0.03,
    )
    face(k, "Mono light", ((272, 282, 9.25), (277, 272, 9.25), (277, 317, 9.25), (272, 318, 9.25)), 0.2, 0.02)
    k.slab("Mono light", facing(9.1), [(262, 316), (278, 316), (278, 321), (260, 321)], 0.3, 0.02)

    k.group = "Starboard wall"
    k.slab("Dock wall", EXIT, [(520, 120), (800, 100), (800, 338), (536, 330)], 0.2, 0, -0.05)
    k.slab("Dock dark", EXIT, [(520, 70), (800, 40), (800, 176), (535, 184)], 0.2, 0.02, 0.05)
    for quad in (
        [(537, 186), (585, 182), (588, 196), (571, 210), (538, 214)],
        [(538, 216), (569, 212), (571, 262), (539, 262)],
        [(539, 264), (571, 264), (572, 331), (540, 330)],
        [(600, 181), (700, 176), (800, 170), (800, 188), (590, 196)],
    ):
        k.slab("Dock wall", EXIT, quad, 0.08, 0.02, 0.02)
    k.slab("Dock dark", EXIT, [(549, 279), (560, 279), (560, 281), (549, 281)], 0.03, 0.004, 0.035)
    k.slab("Rack tan", EXIT, [(566, 289), (571, 289), (571, 331), (566, 331)], 0.06, 0.01, 0.05)
    k.slab("Void", EXIT, [(569, 212), (587, 195.6), (800, 185), (800, 337), (574, 333)], 0.05, 0.01, 0.04)
    k.slab("Exit rust", EXIT, [(569.6, 222), (575, 222), (579, 333), (573, 333)], 0.05, 0.01, 0.08)
    k.slab(
        "Dock bone", EXIT, [(575, 214), (590, 199.6), (720, 193), (720, 336), (580, 333)], 0.1, 0.015, 0.06
    )
    k.slab("Dock wall", EXIT, [(726, 194), (800, 189), (800, 337), (726, 336)], 0.1, 0.015, 0.06)
    for a, b in (
        ((594, 265), (605, 257)),
        ((594, 265), (597.6, 333)),
        ((575, 243), (720, 238)),
        ((676, 262), (676, 336)),
        ((676, 262), (664, 255)),
    ):
        side = (0.9, 0) if abs(b[1] - a[1]) > abs(b[0] - a[0]) else (0, 0.9)
        k.slab("Void", EXIT, [a, b, add(b, side), add(a, side)], 0.01, 0, 0.064)
    k.group = "Exit hatch"
    k.slab("Exit rust", EXIT, [(603, 264), (667, 261), (668, 336), (605.6, 334)], 0.05, 0.01, 0.075)
    k.slab("Exit door", EXIT, [(606, 266), (664.6, 263.4), (665, 335), (608, 333.6)], 0.05, 0.012, 0.09)
    k.slab(
        "Exit rust",
        EXIT,
        [(631.6, 280.6), (660, 280), (660, 281), (632.6, 281.6), (633, 333), (632, 333)],
        0.01,
        0,
        0.096,
    )
    k.slab("Exit door", EXIT, [(636, 285), (658, 284.4), (658.6, 330), (637, 330)], 0.03, 0.008, 0.1)
    for u in (616, 620, 624):
        k.slab("Ledge dull", EXIT, [(u, 331), (u + 2, 331), (u + 2, 332.6), (u, 332.6)], 0.02, 0.003, 0.1)
    k.slab("Dock bone", EXIT, [(605, 256), (637, 253.6), (638.6, 262), (606, 264)], 0.12, 0.03, 0.2)
    k.slab(
        "Exit strip", EXIT, [(607.6, 260), (635, 258.6), (635.6, 262.6), (608.6, 263.6)], 0.06, 0.015, 0.23
    )
    k.group = "Rubble"
    for _ in range(70):
        u = rng.uniform(546, 576)
        v = rng.uniform(332 - (1 - abs(u - 558) / 19) * 9, 334)
        k.ball(
            rng.choice(("Mono steel", "Rack tan", "Mono dark", "Ledge dull")),
            point(u, v, 9.2),
            rng.uniform(0.02, 0.06),
            8,
        )
    k.group = "Service crate"
    face(k, "Rack tan", ((523, 281, 8.0), (541, 300, 8.0), (541, 317, 8.0), (523, 317, 8.0)), 0.8, 0.03)
    k.slab("Dock dark", facing(9.0), [(520, 190), (540, 190), (540, 322), (520, 322)], 0.1, 0.02)
    for u in (522, 532):
        k.tube("Rail steel", [point(u, 240, 8.2), point(u + 0.6, 318 if u < 530 else 282, 8.2)], 0.018, 8)
    for v in (244, 254, 265, 277):
        k.tube("Rail steel", [point(522, v, 8.2), point(532, v, 8.2)], 0.014, 8)
    k.slab("Mono dark", facing(8.3), [(523, 246), (531, 246), (531, 262), (523, 262)], 0.1, 0.02)


def truss(k, a, b, width, d, tone="Truss brown", flange="Oil black"):
    """A rolled beam: a lit web over a black lower flange."""
    (u0, v0), (u1, v1) = a, b
    plane = facing(d)
    k.slab(tone, plane, [(u0, v0), (u1, v1), (u1, v1 + width), (u0, v0 + width)], 0.12, 0.015)
    if flange:
        edge = [(u0, v0 + width), (u1, v1 + width), (u1, v1 + width * 1.75), (u0, v0 + width * 1.75)]
        k.slab(flange, plane, edge, 0.3, 0.01, 0.06)


def roof(k):
    """Rusted sheets, rolled beams and two grimy skylights over the berth."""
    rng = Random(77)
    k.group = "Roof sheets"
    k.slab("Oil black", facing(13.6), [(-260, -140), (900, -140), (900, 200), (-260, 200)], 0.1)
    for _ in range(70):
        u, v = rng.uniform(-220, 820), rng.uniform(-60, 140)
        w, h, lean = rng.uniform(40, 110), rng.uniform(8, 26), rng.uniform(0.28, 0.42)
        tone = rng.choice(("Roof umber", "Roof umber", "Roof ash", "Roof coal"))
        quad = [(u, v), (u + w, v - w * lean), (u + w, v - w * lean + h), (u, v + h)]
        k.slab(tone, facing(rng.uniform(12.6, 13.4)), quad, 0.05, 0.01)
    for u in (196, 330, 420, 470, 540, 640):
        # Ribbed ducts run behind the main beams.
        path = [point(u + i * 4, 34 - i * 1.4 - (u - 196) * 0.05, 12.2) for i in range(24)]
        k.tube("Roof ash", path, 0.09, 10, 0.3)
    k.group = "Skylights"
    k.slab(
        "Sky pale",
        facing(12.0),
        [(303, 58), (326, 47), (367, 30), (361, 70), (365, 76), (358, 92), (340, 97), (318, 88), (305, 72)],
        0.1,
        0.02,
    )
    k.slab(
        "Sky dull",
        facing(11.9),
        [(304, 74), (318, 88), (340, 97), (358, 92), (344, 104), (320, 96), (304, 84)],
        0.1,
        0.02,
    )
    for a, b in (((312, 54), (316, 86)), ((325, 47), (326, 92)), ((349, 38), (346, 97))):
        k.beam("Roof coal", point(*a, 11.8), point(*b, 11.8), 0.03, 0.03)
    k.slab(
        "Sky dull",
        facing(12.0),
        [(536, 62), (550, 50), (576, 42), (616, 30), (600, 54), (606, 68), (590, 80), (552, 80), (538, 74)],
        0.1,
        0.02,
    )
    k.slab("Sky pale", facing(11.9), [(563, 46), (576, 42), (576, 50), (570, 52), (564, 50)], 0.1, 0.02)
    k.slab("Sky pale", facing(11.9), [(582, 41), (610, 32), (598, 50), (582, 54)], 0.1, 0.02)
    k.slab("Sky pale", facing(11.9), [(540, 74), (590, 62), (590, 66), (542, 78)], 0.1, 0.02)
    k.group = "Roof beams"
    for a, b, w, d, tone in (
        ((190, 38), (330, -14), 12, 10.6, "Truss brown"),
        ((280, 56), (460, -4), 9, 10.5, "Truss brown"),
        ((360, 72), (680, -30), 9, 10.4, "Truss brown"),
        ((500, 76), (800, -10), 10, 10.4, "Truss brown"),
        ((520, 104), (800, 30), 8, 10.2, "Truss ash"),
        ((536, 120), (820, 52), 8, 10.1, "Truss brown"),
        ((330, 24), (480, -30), 5, 10.7, "Truss ash"),
        ((420, 22), (560, -20), 5, 10.7, "Truss ash"),
        ((228, 124), (345, 88), 11, 10.0, "Truss brown"),
        ((214, 132), (340, 104), 8, 10.2, "Truss ash"),
        ((300, 150), (372, 96), 14, 9.8, "Truss brown"),
        ((-120, 60), (120, -30), 14, 10.4, "Truss brown"),
        ((640, 96), (840, 40), 10, 9.8, "Truss ash"),
        ((640, 130), (840, 84), 10, 9.8, "Truss brown"),
    ):
        truss(k, a, b, w, d, tone)
    for quad, tone, d in (
        ([(212, 34), (236, 26), (318, 62), (306, 68)], "Truss brown", 10.3),
        ([(228, 34), (241, 29), (282, 48), (281, 58)], "Oil black", 10.2),
        ([(228, 116), (240, 114), (282, 62), (268, 64)], "Truss brown", 9.95),
        ([(276, 64), (290, 60), (330, 82), (318, 86)], "Truss ash", 10.0),
        ([(210, 118), (226, 124), (318, 150), (316, 157), (222, 132), (210, 127)], "Truss ash", 9.9),
        ([(145, 86), (212, 40), (212, 50), (147, 96)], "Truss brown", 8.6),
        ([(146, 74), (212, 28), (212, 40), (146, 86)], "Oil black", 8.7),
        ([(108, 74), (134, 22), (140, 24), (118, 88), (134, 88), (134, 96), (108, 90)], "Truss brown", 8.4),
        ([(88, 52), (136, -4), (146, -4), (110, 72), (108, 130), (92, 130)], "Oil black", 8.2),
        ([(162, 4), (176, -4), (212, 14), (212, 26)], "Oil black", 8.8),
        ([(598, 54), (616, 32), (634, 26), (606, 66)], "Truss ash", 10.0),
        ([(366, 34), (384, 24), (404, 40), (376, 74), (360, 70)], "Roof coal", 11.0),
    ):
        k.slab(tone, facing(d), quad, 0.15, 0.015)
    k.slab("Dock soot", facing(10.3), [(530, 136), (800, 88), (800, 200), (536, 200)], 0.1, 0.02)
    k.slab(
        "Dock ochre", facing(10.0), [(594, 119), (603, 118), (614, 160), (606, 176), (596, 150)], 0.08, 0.02
    )
    k.slab("Dock dark", facing(10.1), [(616, 116), (620, 116), (622, 140), (619, 140)], 0.05, 0.01)


def rigging(k):
    """Hanging freight units, ladders and slack power lines."""
    k.group = "Port roof plate"
    face(
        k,
        "Roof coal",
        ((-260, -60, 4.4), (84, -60, 5.0), (82, 56, 5.0), (70, 63, 4.9), (0, 42, 4.6), (-260, -30, 3.7)),
        0.15,
        0.02,
    )
    face(
        k,
        "Truss brown",
        ((-40, -30, 4.4), (24, -30, 4.5), (18, 4, 4.5), (0, 20, 4.45), (-40, 40, 4.4)),
        0.05,
        0.02,
        0.0,
    )
    rod(k, "Rail steel", [(22, -20, 4.4), (24, 20, 4.4), (27, 34, 4.4)], 0.02)
    k.group = "Port freight unit"
    face(
        k,
        "Void",
        (
            (-260, -24, 3.75),
            (0, 44, 4.65),
            (70, 64, 4.95),
            (108, 74, 5.2),
            (108, 108, 5.1),
            (0, 80, 4.6),
            (-260, 20, 3.7),
        ),
        0.5,
        0.03,
    )
    face(
        k,
        "Unit pale",
        ((-260, 14, 3.7), (0, 79, 4.55), (107, 107, 5.05), (90, 136, 4.8), (0, 118, 4.3), (-260, 74, 3.4)),
        0.12,
        0.02,
    )
    face(
        k,
        "Unit olive",
        (
            (-260, 74, 3.4),
            (0, 118, 4.3),
            (90, 136, 4.8),
            (84, 141, 4.85),
            (74, 140, 4.8),
            (0, 129, 4.35),
            (-260, 90, 3.45),
        ),
        0.4,
        0.02,
    )
    face(
        k,
        "Unit olive",
        ((32, 64, 4.6), (50, 69, 4.7), (48, 90, 4.68), (41, 109, 4.6), (23, 105, 4.5), (31, 86, 4.55)),
        0.06,
        0.012,
        0.05,
    )
    face(k, "Void", ((77, 99, 4.86), (83, 101, 4.9), (74, 117, 4.76), (68, 115, 4.72)), 0.03, 0, 0.03)
    k.ball("Rail steel", point(81, 79.6, 4.9), 0.03, 12)
    face(
        k,
        "Unit dark",
        ((-260, 92, 3.6), (0, 130, 4.5), (84, 143, 5.0), (90, 172, 5.2), (0, 160, 4.7), (-260, 128, 3.8)),
        0.5,
        0.03,
    )
    k.tube("Violet dull", [point(-60, 143, 4.36), point(0, 150, 4.46), point(43, 156.6, 4.66)], 0.008, 8)
    face(
        k, "Mono steel", ((41, 134, 4.6), (43, 134, 4.62), (50, 158, 4.7), (47, 158, 4.68)), 0.03, 0.005, 0.02
    )
    face(
        k,
        "Unit pale",
        ((-260, 128, 3.7), (0, 163, 4.55), (90, 176, 5.05), (80, 189, 4.9), (0, 178, 4.4), (-260, 148, 3.6)),
        0.3,
        0.02,
    )
    face(k, "Void", ((0, 164.6, 4.5), (13, 166, 4.56), (11, 170, 4.52), (0, 168.6, 4.46)), 0.02, 0, 0.03)
    face(k, "Void", ((22, 165, 4.62), (24, 165, 4.63), (19.4, 174, 4.56), (18, 173.6, 4.55)), 0.02, 0, 0.03)
    face(
        k,
        "Unit dark",
        ((-260, 148, 3.65), (0, 178, 4.45), (24, 181, 4.6), (24, 192, 4.65), (0, 190, 4.5), (-260, 164, 3.7)),
        0.3,
        0.02,
    )
    k.group = "Center freight unit"
    face(
        k,
        "Unit dark",
        ((108, 100, 7.4), (160, 106, 7.2), (161, 134, 7.2), (143, 157, 7.0), (108, 150, 7.3)),
        0.4,
        0.02,
    )
    face(k, "Unit olive", ((160, 105, 7.2), (226, 124, 7.5), (226, 150, 7.5), (161, 134, 7.2)), 0.4, 0.02)
    face(k, "Unit pale", ((161, 134, 7.18), (226, 150, 7.48), (208, 171, 7.2), (143, 157, 6.9)), 0.15, 0.02)
    k.tube(
        "Rail steel",
        [
            point(u, v, 7.0)
            for u, v in curve([(159, 108), (160, 103.4), (164, 102.4), (203, 114), (207, 117), (207, 121)], 5)
        ],
        0.02,
        10,
    )
    k.tube("Rail steel", [point(162, 106, 7.05), point(205, 118.6, 7.05)], 0.012, 8)
    for quad in (
        ((181, 127, 7.1), (187, 128, 7.12), (187, 140, 7.12), (181, 139, 7.1)),
        ((188.6, 125, 7.1), (190, 125, 7.1), (190, 141, 7.1), (188.6, 141, 7.1)),
        ((208, 130, 7.2), (209.6, 130, 7.2), (209.6, 146, 7.2), (208, 146, 7.2)),
    ):
        face(k, "Void", quad, 0.03)
    for quad in (
        ((177, 143, 7.0), (183, 144.6, 7.03), (178, 152, 6.95), (172, 150.6, 6.92)),
        ((189, 142, 7.0), (190.4, 142.4, 7.0), (182, 153, 6.95), (180.6, 153, 6.95)),
        ((208, 147, 7.1), (209.6, 147.4, 7.1), (201.6, 157, 7.0), (200, 157, 7.0)),
    ):
        face(k, "Void", quad, 0.02, 0, 0.05)
    face(k, "Unit dark", ((144, 157, 7.2), (208, 171, 7.4), (206, 196, 7.4), (143, 184, 7.2)), 0.4, 0.02)
    for u, v in ((168, 165), (187, 169), (205, 172)):
        k.slab(
            "Mono steel", facing(7.0), [(u, v), (u + 4.4, v + 1), (u + 4.4, v + 24), (u, v + 23)], 0.1, 0.012
        )
    face(k, "Unit olive", ((144, 182, 7.1), (209, 194, 7.35), (209, 199, 7.35), (146, 189, 7.1)), 0.3, 0.02)
    face(k, "Unit pale", ((146, 189, 7.05), (209, 199, 7.3), (200, 208, 7.15), (141, 197, 6.9)), 0.12, 0.02)
    face(k, "Unit olive", ((141, 197, 6.9), (200, 208, 7.15), (199, 211, 7.2), (141, 200, 6.95)), 0.2, 0.015)
    face(k, "Void", ((154, 193, 7.0), (163, 194.6, 7.03), (161, 197.4, 7.0), (152, 196, 6.96)), 0.02, 0, 0.03)
    face(
        k,
        "Void",
        ((168.4, 192, 7.03), (170, 192.4, 7.03), (165.6, 199, 6.98), (164.4, 198.6, 6.98)),
        0.02,
        0,
        0.03,
    )

    k.group = "Port ladders"

    def ladder(rails, rungs, d, tone, bright, r):
        for path in rails:
            k.tube(tone, [point(u, v, d) for u, v in path], r, 12)
        for v in rungs:
            ends = []
            for path in rails:
                for (a, b), (c, e) in zip(path, path[1:]):
                    if b <= v <= e:
                        ends.append((a + (c - a) * (v - b) / (e - b), v))
                        break
            if len(ends) == 2:
                k.tube(bright, [point(ends[0][0], v + 2, d), point(ends[1][0], v - 2, d)], r * 0.7, 10)

    ladder(
        ([(85, -60), (83, 0), (77, 190), (73, 335)], [(95, -60), (94, 0), (87, 190), (82, 362)]),
        (15, 54, 96, 136, 172, 207, 248, 290, 330),
        4.9,
        "Oil black",
        "Rail dark",
        0.022,
    )
    ladder(
        (
            [(136, -60), (135, 0), (132, 160), (129, 220), (127, 306)],
            [(145, -60), (145, 0), (141, 160), (138.4, 220), (137, 306)],
        ),
        (14, 45, 77, 108, 126, 172, 206, 240, 272),
        6.9,
        "Rail dark",
        "Rail steel",
        0.03,
    )
    ladder(
        (
            [(200, -60), (199.6, 0), (198, 110), (195, 210), (194, 292)],
            [(210, -60), (210, 0), (208, 110), (205.6, 210), (204, 296)],
        ),
        (14, 41, 70, 99, 150, 188, 214, 243, 274),
        7.6,
        "Rail dark",
        "Rail steel",
        0.03,
    )
    k.tube("Oil black", [point(30, 178, 4.3), point(29, 230, 4.3), point(26, 280, 4.3)], 0.046, 20)
    k.tube("Oil black", [point(26, 278, 4.3), point(23.6, 350, 4.3)], 0.022, 12)
    k.tube("Oil black", [point(79, 141, 5.0), point(78, 192, 5.0)], 0.03, 12)
    for a, b in (((143, 107), (158, 110)), ((143, 111), (154, 111.6)), ((136, 127), (151, 122))):
        k.tube("Rail steel", [point(*a, 6.8), point(*b, 7.0)], 0.018, 8)
    k.slab("Rail steel", facing(6.9), [(147, 131), (151, 132), (150, 142), (147, 146)], 0.05, 0.01)
    for u, v in ((138, 136), (137.4, 144), (128, 130), (128, 148)):
        k.ball("Rail steel", point(u, v, 6.7), 0.026, 10)

    k.group = "Slack lines"
    for finish, r, d, path in (
        ("Wire steel", 0.009, 7.4, [(145, 47), (156, 58), (168, 68), (182, 73), (196, 70), (206, 65)]),
        ("Wire dark", 0.012, 7.6, [(172, 18), (164, 38), (156, 60), (150, 78), (146, 92)]),
        (
            "Wire steel",
            0.012,
            5.4,
            [(62, 186), (70, 192), (80, 194.4), (92, 190), (103, 178), (111, 166), (117, 154)],
        ),
        ("Wire dark", 0.025, 7.6, [(214, -30), (213.6, 30), (212.6, 60)]),
        ("Wire dark", 0.026, 8.2, [(229, -30), (228, 58), (228, 130), (227, 200), (224, 270), (221, 326)]),
        ("Wire dark", 0.015, 8.4, [(239, 44), (234, 62), (231, 78)]),
        ("Wire dark", 0.013, 8.3, [(228, 70), (225, 100), (221, 124)]),
        ("Wire dark", 0.018, 8.4, [(262, 74), (268, 96), (276, 122), (283, 146), (290, 166)]),
        (
            "Wire dark",
            0.0275,
            7.2,
            [
                (261, -10),
                (261, 40),
                (264, 66),
                (270, 80),
                (276, 82),
                (281, 70),
                (284, 40),
                (289, 14),
                (294, 8),
                (298, 20),
                (300, 60),
            ],
        ),
        ("Wire steel", 0.018, 7.0, [(300, -30), (301, 40), (303, 78), (306, 104), (309, 132), (312, 150)]),
        (
            "Wire dark",
            0.025,
            7.0,
            [(328, -30), (328, 40), (326, 84), (323, 122), (318, 146), (314, 154), (310, 148)],
        ),
        ("Wire steel", 0.0135, 6.9, [(326, -30), (326.4, 50), (325, 84), (321, 122), (316, 144)]),
        (
            "Wire steel",
            0.014,
            6.8,
            [(330, -30), (327, 56), (330, 76), (336, 90), (345, 97), (355, 94), (361, 84), (364, 72)],
        ),
        ("Wire dark", 0.018, 6.9, [(344, 100), (346, 140), (350, 156), (357, 158), (362, 146), (364, 110)]),
        ("Wire steel", 0.0165, 5.6, [(363, 98), (363.4, 126), (364, 150)]),
        ("Wire steel", 0.012, 5.6, [(370, 100), (370.4, 116), (371, 132)]),
        ("Wire light", 0.009, 5.6, [(365, 92), (370, 94), (372, 100), (369, 112), (366, 115)]),
        ("Wire dark", 0.025, 6.6, [(458, -20), (458, 20), (456, 48)]),
        ("Wire dark", 0.025, 6.6, [(470, -20), (474, 20), (480, 56)]),
        ("Wire dark", 0.025, 7.4, [(521, -30), (521, 20), (518, 62)]),
        ("Wire steel", 0.016, 5.3, [(398.6, 78), (399, 110), (398, 150), (398, 196)]),
        ("Wire steel", 0.016, 5.2, [(403.6, 66), (404.4, 110), (404.6, 150), (405, 196)]),
        (
            "Wire dark",
            0.025,
            8.0,
            [(576, -20), (578, 40), (581, 80), (584, 118), (588, 150), (592, 156), (596, 146), (597, 118)],
        ),
        ("Wire dark", 0.02, 8.1, [(582, -20), (583, 34), (585, 60), (585, 100)]),
        ("Wire dark", 0.025, 8.1, [(592, -20), (593, 34), (595, 70), (596, 116)]),
        ("Wire light", 0.0105, 6.4, [(351, 232), (350, 212), (351, 202), (355, 201), (357, 212), (361, 221)]),
        ("Wire light", 0.012, 6.4, [(355, 233), (357, 230)]),
        ("Wire light", 0.012, 6.4, [(361.6, 222), (362, 204), (364, 201.4)]),
        (
            "Wire light",
            0.0135,
            6.3,
            [(361, 220), (365, 229), (371, 231.6), (376, 224), (380, 213), (384, 207)],
        ),
        ("Wire light", 0.0105, 6.3, [(387, 207), (385, 210), (384.6, 226), (386, 242)]),
        ("Wire light", 0.0105, 5.7, [(399, 240), (400, 243), (402.4, 246)]),
        (
            "Cable",
            0.0165,
            6.3,
            [(361, 270), (366, 288), (371, 301), (375, 303), (380, 294), (384, 280), (388, 266)],
        ),
        ("Cable", 0.013, 6.4, [(371, 306), (376, 312), (381, 326), (388, 338)]),
    ):
        k.tube(finish, [point(u, v, d) for u, v in curve(path, 9)], r, 12)
    for u, v in ((355, 233.6), (386, 242.6), (402.4, 246)):
        k.ball("Bolt", point(u, v, 6.0), 0.02, 10)
    k.tube("Wire dark", hang(point(-150, 150, 5.6), point(20, 186, 5.6), 0.5), 0.018, 10)
    k.tube("Wire dark", hang(point(640, 60, 7.6), point(780, 40, 7.6), 1.1), 0.024, 10)
    k.tube("Wire steel", hang(point(620, 44, 7.4), point(720, 20, 7.4), 1.7), 0.018, 10)
    k.group = "Hanging plug"
    k.tube(
        "Wire steel",
        [point(u, v, 7.2) for u, v in ((588, -40), (589, 60), (590, 150), (592, 226))],
        0.019,
        12,
    )
    x, y, z = point(592, 233, 7.2)
    k.lathe(
        "Charred",
        (x, y, z),
        "z",
        [
            (-0.2, 0.04),
            (-0.19, 0.056),
            (-0.05, 0.062),
            (-0.04, 0.084),
            (0.09, 0.086),
            (0.1, 0.05),
            (0.17, 0.045),
        ],
        28,
        0.004,
        False,
    )


def pedestals(k):
    """Two slanted consoles, with lit glass left to the game."""
    k.group = "Map pedestal"
    front = upright(FLOOR.at(157, 386), FLOOR.at(228, 379))
    port = upright(FLOOR.at(137, 383), FLOOR.at(157, 386))
    k.slab("Pedestal olive", front, [(157.6, 336), (229, 330), (228, 379), (157, 386)], 0.9, 0.02)
    k.slab("Pedestal dark", port, [(139, 280), (157.6, 338), (157, 386), (137, 383)], 0.05, 0.01)
    for j, u in enumerate((165, 176, 188, 199, 210, 221)):
        base = 385.6 - (u - 157) * 0.1
        bar = [
            (u + 8, base - 23),
            (u + 12.6, base - 23.6),
            (u + 4 + j * 0.2, base - 0.6),
            (u - 1, base - 0.2),
        ]
        k.slab("Plinth ochre", front, [(min(p, 227.6), q) for p, q in bar], 0.004, 0, 0.004)
    for u in (141, 147, 152):
        k.slab(
            "Plinth ochre",
            port,
            [(u, 366), (u + 2.6, 366.4), (u + 4.4, 384.4), (u + 1.6, 384)],
            0.004,
            0,
            0.004,
        )
    k.slab("Pedestal olive", front, [(159, 341), (184, 339), (184, 374), (159, 377)], 0.05, 0.01, 0.02)
    k.slab("Void", front, [(185, 339), (186.6, 338.8), (186.6, 373), (185, 373.4)], 0.02, 0, 0.012)
    k.slab("Pedestal rim", front, [(187, 339), (188, 339), (188, 368), (187, 368)], 0.02, 0.003, 0.015)
    k.slab("Oil black", front, [(175, 348), (181, 347.4), (181, 359.6), (175, 360.4)], 0.02, 0, 0.026)
    k.slab("Pedestal rim", front, [(181, 347), (182.2, 347), (182.2, 360), (181, 360)], 0.03, 0.004, 0.032)
    k.slab("Ledge", front, [(175.4, 360.6), (181.4, 359.6), (181.4, 361), (175.4, 362)], 0.05, 0.004, 0.05)
    k.slab("Ledge", front, [(174, 376), (187, 373), (187, 374.6), (174, 377.6)], 0.06, 0.004, 0.06)
    k.tube("Ledge dull", [port.at(138, 364, 0.03), port.at(152.6, 367.4, 0.03)], 0.012, 10)
    glass = SCREENS["Map"]
    k.slab(
        "Pedestal rim",
        CHART,
        [(158, 326), (213, 321.4), (224, 322), (229, 331), (159, 339)],
        0.14,
        0.018,
        0.03,
    )
    k.slab(
        "Pedestal rim",
        CHART,
        [(139, 276), (143, 275), (148, 283), (163, 325), (158, 338), (153, 326)],
        0.14,
        0.018,
        0.05,
    )
    k.slab(
        "Pedestal shade",
        CHART,
        [(192, 275.6), (198.6, 275.6), (222, 322), (229, 331), (217, 323), (203, 294)],
        0.14,
        0.018,
        0.05,
    )
    k.slab("Pedestal rim", CHART, [(196, 287), (198.6, 286), (213, 320), (209.6, 321.4)], 0.08, 0.01, 0.06)
    k.slab("Pedestal rim", CHART, [(147, 283.4), (195, 283.4), (197, 289.6), (149, 290.4)], 0.1, 0.012, 0.03)
    k.slab(
        "Pedestal shade", CHART, [(148, 286.6), (196, 286.4), (197, 289.6), (149, 290.4)], 0.1, 0.008, 0.036
    )
    k.slab("Oil black", CHART, patch(glass, -0.05, -0.05, 1.05, 1.05), 0.06, 0, -0.02)
    k.slab("Screen", CHART, glass, 0.012, 0, 0.0)
    k.frame("Charred", CHART, patch(glass, -0.03, -0.04, 1.03, 1.03), glass, 0.02, 0.003, 0.012)
    k.group = "Pump locker"
    fore = upright(FLOOR.at(109, 381), FLOOR.at(122, 384.4))
    aft = upright(FLOOR.at(122, 384.4), FLOOR.at(137.6, 382))
    k.slab("Pedestal dark", fore, [(110, 320), (123, 320), (122, 384.4), (109, 381)], 0.5, 0.012)
    k.slab("Pedestal olive", aft, [(123, 320), (138.6, 303), (138, 382), (122, 384.4)], 0.5, 0.012)
    face(
        k,
        "Pedestal olive",
        ((110, 320, 6.7), (121, 302, 7.1), (139, 302, 7.05), (123, 320, 6.62)),
        0.05,
        0.01,
    )
    face(
        k,
        "Pedestal rim",
        ((135, 302.6, 6.98), (139, 302.4, 7.0), (125, 319, 6.56), (123, 320.6, 6.56)),
        0.04,
        0.006,
    )
    k.slab("Pedestal dark", facing(6.86), [(105, 328), (110, 320), (110, 380), (105, 375)], 0.3, 0.012)
    k.slab("Pedestal shade", fore, [(114, 320), (118, 320), (118, 355), (114, 355)], 0.04, 0.008, 0.03)
    k.slab(
        "Ledge dull", fore, [(113.6, 355), (118.2, 355.4), (118.2, 356.6), (113.6, 356.4)], 0.05, 0.004, 0.05
    )
    x, y, z = aft.at(134.6, 319.6, 0.02)
    k.ball("Oil black", (x, y, z), 0.055, 18)
    for v in (316.6, 323.6):
        k.ball("Ledge", aft.at(135, v, 0.04), 0.024, 12)
    path = [
        (134, 270),
        (130, 275),
        (133, 279),
        (132, 281),
        (135, 286),
        (143, 289),
        (152, 290),
        (161, 295),
        (164, 302),
        (161, 308),
        (152, 310.4),
        (147, 315),
        (145, 326),
        (144.4, 342),
        (142, 350.6),
        (139, 353),
        (135.4, 350),
        (134.4, 342),
        (136, 330),
        (138, 322),
        (136, 319),
    ]
    depth = [7.0] * 5 + [6.8, 6.75, 6.7, 6.6, 6.5, 6.4, 6.35] + [6.3] * 7 + [6.4, 6.5]
    k.tube("Wire steel", curve([point(u, v, d) for (u, v), d in zip(path, depth)], 6), 0.016, 12)
    line = [
        (130, 236),
        (139, 238),
        (145, 236),
        (138, 228),
        (135, 220),
        (141, 216),
        (145, 212),
        (141, 206),
        (136, 200),
    ]
    k.tube("Wire steel", [point(u, v, 6.6) for u, v in curve(line, 7)], 0.016, 12)
    k.tube(
        "Wire steel", [point(u, v, 6.6) for u, v in curve([(128, 276), (131, 272), (135, 270)], 5)], 0.018, 12
    )

    k.group = "Relay console"
    glass = SCREENS["Network"]
    face(k, "Oil black", ((105, 418, 3.3), (-190, 478, 2.75), (-190, 700, 2.75), (104, 700, 3.3)), 0.7, 0.02)
    face(
        k,
        "Pedestal dark",
        (
            (72, 334, 4.15),
            (86, 366, 3.85),
            (101, 386, 3.7),
            (105, 418, 3.32),
            (104, 640, 3.32),
            (100, 420, 4.0),
            (74, 380, 4.2),
        ),
        0.04,
        0.01,
    )
    k.slab(
        "Pedestal rim",
        RELAY,
        [(-190, 446), (0, 418), (82, 402), (100, 400), (105, 418), (0, 440), (-190, 480)],
        0.12,
        0.018,
        0.03,
    )
    k.slab(
        "Pedestal shade",
        RELAY,
        [(68, 346), (71, 336), (76, 337), (105, 417), (96, 408), (83, 403)],
        0.12,
        0.018,
        0.05,
    )
    k.slab("Pedestal rim", RELAY, [(67, 352), (70.6, 348), (96, 402), (84, 403)], 0.1, 0.014, 0.04)
    k.slab(
        "Pedestal shade",
        RELAY,
        [(-190, 366), (0, 350.6), (70, 344.6), (68, 349.6), (0, 356), (-190, 374)],
        0.12,
        0.018,
        0.05,
    )
    k.slab(
        "Oil black",
        RELAY,
        [(-190, 374), (0, 356), (68, 349.6), (68, 354), (0, 361), (-190, 380)],
        0.06,
        0,
        0.01,
    )
    k.slab(
        "Pedestal dark",
        RELAY,
        [(-190, 376), (0, 358), (68, 351), (86, 404), (0, 420), (-190, 450)],
        0.08,
        0,
        -0.03,
    )
    k.slab("Pedestal shade", RELAY, [(-190, 378), (-3, 361.4), (-3, 416), (-190, 447)], 0.05, 0.01, 0.0)
    k.slab("Screen", RELAY, glass, 0.012, 0, -0.005)
    k.frame("Charred", RELAY, patch(glass, -0.03, -0.02, 1.02, 1.02), glass, 0.02, 0.003, 0.01)
    for u, v, w in ((8, 443, 24), (11, 452, 12), (10, 473, 12), (-60, 458, 26), (-58, 470, 14)):
        face(
            k,
            "Ledge dull",
            ((u, v, 3.02), (u + w, v - w * 0.2, 3.06), (u + w, v - w * 0.2 + 1.8, 3.06), (u, v + 1.8, 3.02)),
            0.02,
            0.003,
            0.02,
        )
    rivets(k, "Bolt", RELAY, (4, 433), (98, 412), 7, 0.007, 0.035)


def deck(k):
    """Wet plates, drains, puddles and the long power line."""
    rng = Random(3)
    k.group = "Dock deck"
    k.slab("Wet deck", FLOOR, [(-420, 292), (1060, 292), (1060, 640), (-420, 640)], 0.1)
    # Laid sheets give the floor uneven, overlapping seams.
    for quad in (
        [(-60, 344), (120, 338), (170, 352), (20, 372)],
        [(232, 344), (420, 352), (350, 372), (232, 360)],
        [(110, 402), (300, 398), (420, 424), (230, 430), (110, 446)],
        [(524, 342), (760, 350), (760, 384), (540, 376)],
        [(560, 386), (760, 394), (760, 430), (640, 416)],
        [(330, 436), (560, 446), (470, 520), (300, 520)],
        [(100, 452), (180, 440), (190, 520), (90, 520)],
        [(590, 462), (780, 480), (780, 560), (520, 560)],
    ):
        k.slab(rng.choice(("Wet deck", "Wet deck dark")), FLOOR, quad, 0.02, 0.004, 0.008)
    for a, b in (
        ((100, 468), (178, 449)),
        ((118, 406), (190, 398)),
        ((282, 404), (326, 420)),
        ((326, 416), (384, 430)),
        ((466, 429), (524, 441)),
        ((542, 445), (596, 456)),
        ((602, 458), (720, 482)),
        ((620, 372), (720, 376)),
        ((580, 344), (690, 350)),
    ):
        for i in range(16):
            # Short cleats ride along each seam.
            p = blend(a, b, (i + 0.2) / 16)
            q = blend(a, b, (i + 0.7) / 16)
            k.slab("Deck cleat", FLOOR, [p, q, add(q, (-0.8, 1.6)), add(p, (-0.8, 1.6))], 0.012, 0.002, 0.018)
    k.slab("Deck cleat", FLOOR, [(632, 404), (640, 404), (572, 490), (556, 490)], 0.03, 0.006, 0.02)
    k.slab("Oil black", FLOOR, [(640, 405), (641.4, 405), (573, 491), (571, 491)], 0.03, 0, 0.022)
    for a, b in (
        ((520, 354), (560, 345)),
        ((544, 360), (556, 356)),
        ((584, 336), (590, 333.4)),
        ((608, 384), (624, 371)),
        ((420, 440), (466, 428)),
        ((232, 352), (320, 356)),
    ):
        k.slab("Oil black", FLOOR, [a, b, add(b, (0.6, 1)), add(a, (0.6, 1))], 0.01, 0, 0.012)
    k.group = "Deck puddles"
    for u, v, a, b in (
        (128, 392, 40, 11),
        (262, 340, 44, 7),
        (356, 345, 40, 4.6),
        (330, 382, 52, 11),
        (560, 416, 66, 24),
        (610, 353, 56, 4.4),
        (380, 462, 78, 22),
        (330, 500, 70, 22),
        (700, 410, 40, 10),
        (20, 346, 60, 5),
    ):
        k.slab("Puddle", FLOOR, pool(rng, u, v, a, b), 0.003, 0, 0.0125)
    k.group = "Deck hatch"
    pit = [(230, 363), (284, 378), (334, 363), (300, 355), (258, 354.6)]
    k.slab("Void", FLOOR, pit, 0.01, 0, 0.02)
    k.slab(
        "Wet deck dark",
        FLOOR,
        [(236, 362), (284, 375), (326, 362.6), (300, 356), (259, 355.6)],
        0.03,
        0.006,
        0.03,
    )
    k.slab(
        "Mono dark",
        FLOOR,
        [(257, 361), (262, 356), (300, 356), (307, 361), (290, 366), (270, 366)],
        0.05,
        0.01,
        0.06,
    )
    k.group = "Raised plate"
    k.slab(
        "Wet deck dark",
        level(0.08),
        [(180, 416), (232, 405), (300, 411), (320, 444), (336, 460), (190, 477)],
        0.02,
        0.004,
    )
    k.slab("Oil black", level(0.06), [(180, 416), (300, 411), (320, 444), (336.4, 460.6), (190, 478)], 0.06)
    k.group = "Scrap"
    for tone, quad in (
        ("Mono steel", [(134, 419), (152, 414), (168, 416), (150, 422)]),
        ("Exit rust", [(140, 420), (154, 417), (153, 419), (142, 421)]),
        ("Mono dark", [(156, 420), (172, 409), (182, 409), (174, 425), (164, 426)]),
        ("Mono steel", [(162, 416), (176, 408), (180, 410), (168, 420)]),
        ("Mono steel", [(144, 427), (166, 426), (182, 438), (178, 441)]),
        ("Mono dark", [(182, 412), (196, 406), (204, 408), (190, 415)]),
        ("Mono steel", [(192, 412), (198, 406), (201, 407), (195, 413)]),
    ):
        k.slab(tone, FLOOR, quad, 0.03, 0.006, rng.uniform(0.03, 0.09))
    for u in (130, 134, 138, 156, 160, 164):
        k.slab(
            "Deck cleat", FLOOR, [(u, 409), (u + 2, 409), (u + 3.4, 415), (u + 1.4, 415)], 0.02, 0.003, 0.03
        )
    k.group = "Power line"
    for radius, tone, path in (
        (
            0.0202,
            "Wire steel",
            [
                (170, 389),
                (190, 386),
                (210, 381),
                (232, 378.6),
                (260, 380.6),
                (300, 380.6),
                (336, 380.6),
                (352, 383),
                (358, 388),
                (350, 393),
                (330, 397),
                (306, 398.4),
                (284, 397),
                (268, 393),
                (263, 388),
                (268, 384),
                (280, 382),
            ],
        ),
        (
            0.0202,
            "Wire steel",
            [
                (350, 382),
                (366, 384),
                (373, 388.6),
                (368, 392),
                (350, 392),
                (326, 392.6),
                (310, 395),
                (298, 398),
            ],
        ),
        (
            0.0245,
            "Wire steel",
            [
                (296, 400),
                (318, 405),
                (346, 410),
                (366, 415),
                (380, 422),
                (390, 430),
                (408, 436),
                (440, 442),
                (480, 445),
                (520, 443),
                (545, 439),
                (553, 434),
                (548, 429),
                (538, 422),
                (540, 415),
                (553, 406),
                (559, 399),
                (554, 392),
                (543, 388),
            ],
        ),
        (
            0.0187,
            "Wire steel",
            [(281, 350), (300, 353), (330, 353.4), (358, 353), (366, 350.6), (374, 348.6), (400, 347.6)],
        ),
        (0.0216, "Wire dark", [(-140, 420), (-60, 392), (20, 366), (70, 352), (112, 350)]),
        (0.0245, "Wire dark", [(566, 470), (620, 456), (680, 462), (720, 448), (800, 452)]),
    ):
        k.tube(tone, [FLOOR.at(u, v, radius + 0.03) for u, v in curve(path, 10)], radius, 12)
    k.tube("Mono dark", [FLOOR.at(133, 389, 0.06), FLOOR.at(166, 388, 0.06)], 0.034, 16)
    for a, b in (((133, 389), (141, 388.8)), ((159, 388.2), (168, 388))):
        k.tube("Mono light", [FLOOR.at(*a, 0.06), FLOOR.at(*b, 0.06)], 0.046, 18)
    path = curve(
        [
            FAR.at(298, 322, 0.16),
            FAR.at(292, 328, 0.3),
            (*FLOOR.at(287, 342, 0.2)[:2], 0.22),
            FLOOR.at(283, 350, 0.05),
        ],
        8,
    )
    k.tube("Wire light", path, 0.018, 10)
    k.ball("Ledge", FAR.at(298.6, 322, 0.14), 0.05, 16)


def dock():
    kit = Set()
    for part in (roof, gate, berth, rigging, far_monolith, near_monolith, pedestals, deck):
        part(kit)
    return kit

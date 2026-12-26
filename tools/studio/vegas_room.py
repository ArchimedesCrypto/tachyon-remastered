"""Vegas mezzanine. Camera-space traces on solid cabinetry, decks and hull panels.

The broad room plate locates the glass, stair and rails. The small casino view
supplies the lit attract mode, open ports and tighter vertical framing.
"""

from math import cos, pi, sin, tau
from random import Random

from .concourse import cabinet, louvres, rivets
from .galspan_room import rounded
from .sightline import Set, blend, clip, curve, facing, inside, patch, point, through

# Clockwise from upper left. Only these four panes are reserved for overlays.
SCREENS = {
    "Network": ((222, 291), (260, 300), (256, 340), (217, 331)),
    "Pilot": ((300, 309), (348, 320), (343, 363), (294, 351)),
    "Contracts": ((370, 328), (423, 341), (417, 385), (364, 372)),
    "Settings": ((562, 31), (650, 31), (659, 73), (571, 72)),
}

MARQUEES = (
    ((36, 27), (175, 33), (147, 74), (12, 81)),
    ((239, 34), (315, 32), (288, 79), (216, 84)),
    ((386, 32), (479, 30), (493, 83), (405, 81)),
    SCREENS["Settings"],
)
BAY = ((500, 109), (666, 123), (641, 223), (484, 207))
CHART = ((491, 215), (591, 224), (580, 311), (486, 298))


def rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def panel(k, plane, quad, finish, lift, depth=0.04, bevel=0.008, radius=0.09):
    k.slab(finish, plane, rounded(quad, radius), depth, bevel, lift)


def rail(k, plane, path, radius, lift=0, finish="Chrome trim"):
    k.tube(finish, [plane.at(u, v, lift) for u, v in path], radius, 16)


def roller(k, plane, quad, ribs, rise):
    """Rolled sheet hood with ribs following its curved cross section."""

    def edge(s):
        return [
            plane.at(*inside(quad, s, 1 - cos(t)), rise * (sin(t) - 1))
            for t in (pi * i / 32 for i in range(17))
        ]

    k.skin("Chrome", edge(0), edge(1), (0, 0.04, -0.022), 0.006)
    for t in (4, 10, 13):
        k.skin(
            "Chrome trim",
            [(x, y - 0.004, z) for x, y, z in edge(0.08)[t : t + 2]],
            [(x, y - 0.004, z) for x, y, z in edge(0.91)[t : t + 2]],
            (0, 0.018, -0.009),
            0.002,
        )
    for s in (0, 1):
        arc = edge(s)
        # End cheeks close the rolled cover back into the carcass.
        rear = [blend(arc[0], arc[-1], j / 16) for j in range(17)]
        k.skin("Gunmetal", arc[1:-1], rear[1:-1], (0.024, 0, 0), 0.004)
    for s in ribs:
        k.tube("Charred", edge(s), 0.009)
    for s in (0.015, 0.985):
        k.tube("Chrome trim", edge(s), 0.014)


def keypad(k, q, d):
    plane = through((*q[0], d), (*q[1], d - 0.08), (*q[3], d - 0.25))
    panel(k, plane, q, "Gunmetal", 0, 0.19, 0.013)
    panel(k, plane, patch(q, 0.045, 0.07, 0.955, 0.89), "Charred", 0.012)
    for row in range(4):
        for col in range(7):
            s, t = 0.095 + col * 0.118, 0.14 + row * 0.176
            finish = ("Key bone", "Brushed", "Ash light", "Key bone")[(row + col) % 4]
            if row == 0 and col in (1, 5):
                finish = "Pip red" if col == 5 else "Pip green"
            k.slab(finish, plane, patch(q, s, t, s + 0.087, t + 0.12), 0.02, 0.003, 0.03)
    rivets(
        k,
        "Polished",
        plane,
        inside(q, 0.07, 0.9),
        inside(q, 0.93, 0.9),
        2,
        0.008,
        0.016,
    )


def console(k):
    # The three sheet-metal rolls lean forward and step toward the eye.
    for i, (name, q, depth) in enumerate(
        (
            ("Network", ((209, 278), (267, 291), (258, 401), (204, 382)), 4.58),
            ("Pilot", ((288, 296), (357, 311), (346, 428), (282, 407)), 4.31),
            ("Contracts", ((357, 312), (432, 330), (420, 454), (346, 428)), 4.07),
        )
    ):
        k.group = name + " pedestal"
        plane = through((*q[0], depth), (*q[1], depth - 0.18), (*q[3], depth - 0.13))
        # Feet continue down from the rolled doors to the shared floor.
        foot = patch(q, 0.045, 0.91, 0.96, 1)
        k.skin(
            "Plate",
            [plane.at(*pt, -0.014) for pt in foot[3:1:-1]],
            [(*plane.at(*pt, -0.014)[:2], 0.006) for pt in foot[3:1:-1]],
            (0, 0.42, 0),
            0.018,
        )
        panel(k, plane, q, "Brushed dark", 0, 0.75, 0.024, 0.035)
        panel(k, plane, patch(q, 0.04, 0.04, 0.96, 0.98), "Plate", 0.01, 0.04, 0.01, 0.04)
        glass = SCREENS[name]
        cabinet(
            k,
            plane.shifted(0.035),
            glass,
            (0.102, 0.125),
            0.12,
            "Gunmetal",
            "Polished",
            0.04,
        )
        k.slab(
            "Brushed light",
            plane,
            patch(glass, -0.11, 1.04, 1.09, 1.14),
            0.04,
            0.006,
            0.085,
        )
        hood = patch(q, 0, -0.315, 1, 0.012)
        roller(k, plane, hood, (0.08, 0.9), 0.46)
        for s in (0.015, 0.985):
            rail(
                k,
                plane,
                [inside(q, s, 0), inside(q, s, 0.96)],
                0.012,
                0.018,
                "Gunmetal",
            )
        for t, finish in ((-0.015, "Chrome trim"), (0.018, "Soot"), (0.039, "Frosted")):
            k.slab(finish, plane, patch(q, 0.19, t, 0.83, t + 0.013), 0.018, 0.003, 0.026)
        lower = patch(q, 0.13, 0.57, 0.87, 0.91)
        panel(k, plane, lower, "Charred", 0.023)
        if i:
            panel(k, plane, patch(q, 0.25, 0.922, 0.74, 0.975), "Soot", 0.024)
        else:
            panel(k, plane, patch(lower, 0.05, 0.04, 0.95, 0.72), "Brushed dark", 0.038)
            panel(k, plane, patch(lower, 0.16, 0.77, 0.84, 0.93), "Plate", 0.04)
        rivets(
            k,
            "Chrome trim",
            plane,
            inside(q, 0.075, 0.95),
            inside(q, 0.92, 0.95),
            2,
            0.012,
            0.022,
        )
    k.group = "Center spine"
    spine = through((267, 286, 4.38), (288, 292, 4.31), (258, 400, 4.26))
    q = [(266, 286), (290, 292), (282, 408), (257, 400)]
    panel(k, spine, q, "Plate", 0, 0.65, 0.015)
    roller(k, spine, patch(q, 0, -0.31, 1, 0.05), (0.12, 0.86), 0.3)
    for t in (0.12, 0.38, 0.66):
        panel(k, spine, patch(q, 0.12, t, 0.86, t + 0.19), "Gunmetal", 0.022)
    louvres(k, spine, patch(q, 0.19, 0.42, 0.8, 0.59), 5)
    k.group = "Input trays"
    keypad(k, [(302, 367), (338, 376), (332, 402), (294, 392)], 3.98)
    keypad(k, [(374, 386), (413, 396), (404, 423), (365, 412)], 3.72)
    k.group = "Reader stack"
    desk = through((216, 244, 5.14), (453, 285, 4.54), (213, 280, 4.5))
    panel(
        k,
        desk,
        [(211, 245), (372, 239), (462, 275), (426, 331)],
        "Gunmetal",
        0,
        0.22,
        0.02,
    )
    for x, y, w in ((322, 253, 71), (394, 265, 29)):
        front = [
            (x, y),
            (x + w, y + w * 0.15),
            (x + w - 3, y + w * 0.15 + 13),
            (x - 3, y + 13),
        ]
        p = through((*front[0], 4.55), (*front[1], 4.55 - w * 0.002), (*front[3], 4.51))
        panel(k, p, front, "Plate", 0, 0.36, 0.018)
        for t in (0.26, 0.49, 0.72):
            k.slab("Glow teal", p, patch(front, 0.1, t, 0.9, t + 0.068), 0.01, 0.001, 0.01)
        top = [(x + 25, y - 17), (x + w + 23, y - 17 + w * 0.15), front[1], front[0]]
        p = through((*top[0], 4.94), (*top[1], 4.94 - w * 0.002), (*top[3], 4.55))
        panel(k, p, top, "Gunmetal", 0, 0.08, 0.012)
        panel(k, p, patch(top, 0.12, 0.21, 0.88, 0.74), "Brushed", 0.023)
        rivets(
            k,
            "Polished",
            p,
            inside(top, 0.16, 0.5),
            inside(top, 0.81, 0.5),
            4,
            0.014,
            0.031,
        )


def chart(k):
    k.group = "Navigator"
    q = CHART
    p = through((*q[0], 4.8), (*q[1], 4.54), (*q[3], 4.51))
    panel(k, p, patch(q, -0.06, -0.07, 1.06, 1.06), "Brushed dark", 0, 0.19, 0.02)
    panel(k, p, q, "Chart well", 0.015)
    for pad, finish in (
        (0.016, "Chrome trim"),
        (0.056, "Glow green"),
        (0.084, "Glow bottle"),
    ):
        border = patch(q, pad, pad, 1 - pad, 1 - pad)
        rail(k, p, border + border[:1], 0.006, 0.029, finish)
    for i in range(15):
        s = 0.1 + i * 0.055
        for a, b in (((s, 0.09), (s, 0.91)), ((0.09, s), (0.91, s))):
            rail(k, p, [inside(q, *a), inside(q, *b)], 0.002, 0.025, "Glow bottle")

    # A tilted latitude/longitude cage in front of the etched reticle.
    def globe(a, b):
        x, y, z = cos(a) * cos(b), sin(a) * cos(b), sin(b)
        return p.at(
            *inside(
                q,
                0.5 + 0.34 * (x * 0.94 - z * 0.34),
                0.46 - 0.37 * (z * 0.94 + x * 0.34),
            ),
            0.065 + 0.025 * y,
        )

    for j in range(12):
        k.tube(
            "Chart wire",
            [globe(j * pi / 6, pi * (i / 32 - 0.5)) for i in range(33)],
            0.0025,
            6,
        )
    for j in range(-5, 6):
        k.tube(
            "Chart wire",
            [globe(tau * i / 48, j * pi / 12) for i in range(49)],
            0.0025,
            6,
        )
    for s, t in ((0.27, 0.42), (0.47, 0.5), (0.69, 0.29), (0.65, 0.66), (0.42, 0.72)):
        k.ball("Glow green", p.at(*inside(q, s, t), 0.103), 0.017, 10)
    for i in range(27):
        s = 0.24 + i * 0.02
        k.slab(
            "Glow green",
            p,
            patch(q, s, 0.91 - (i * 7 % 11) * 0.006, s + 0.009, 0.93),
            0.008,
            0,
            0.04,
        )
    k.slab("Chart veil", p, q, 0.005, 0, 0.135)
    for s in (0, 1):
        rail(k, p, [inside(q, s, 0.56), inside(q, s, 1.04)], 0.036, 0.046)
        k.ball("Polished", p.at(*inside(q, s, 0.58), 0.046), 0.05)
    table = [(490, 283), (616, 299), (577, 346), (442, 325)]
    plane = through((*table[0], 5.03), (*table[1], 4.8), (*table[3], 4.1))
    panel(k, plane, table, "Charred", 0, 0.16, 0.018)
    for s in (0.028, 0.51):
        panel(
            k,
            plane,
            patch(table, s, 0.43, s + 0.456, 0.91),
            "Brushed",
            0.019,
            0.03,
            0.008,
        )
    for x, y in ((480, 274), (601, 275)):
        k.tube("Polished", [point(x, y, 4.7), point(x - 13, y + 47, 4.14)], 0.033)


def slots(k):
    rng = Random(77)
    # Left return, then the four canted machines on the raised landing.
    for index, (x, y, w, h, d) in enumerate(
        (
            (-148, 227, 73, 144, 5.6),
            (-72, 216, 69, 137, 6.1),
            (-4, 207, 58, 127, 6.65),
            (194, 175, 30, 103, 8.06),
            (221, 166, 27, 98, 8.26),
            (246, 161, 25, 93, 8.51),
            (269, 154, 23, 90, 8.76),
        )
    ):
        k.group = f"Reel cabinet {index + 1}"
        q = [
            (x, y),
            (x + w, y - w * 0.21),
            (x + w + h * 0.13, y + h - w * 0.21),
            (x + h * 0.15, y + h),
        ]
        p = through((*q[0], d), (*q[1], d + 0.17), (*q[3], d - 0.18))
        panel(k, p, patch(q, 0.04, 0.86, 0.98, 1.42), "Charred", -0.022, 0.53, 0.018)
        panel(k, p, q, "Gunmetal", 0, 0.71, 0.025, 0.04)
        side = [
            (x - w * 0.92, y - w * 0.22),
            q[0],
            q[3],
            (x - w * 0.67, y + h - w * 0.27),
        ]
        flank = through((*side[0], d + 0.63), (*q[0], d), (*q[3], d - 0.18))
        panel(k, flank, side, "Brushed dark", 0, 0.08, 0.016)
        panel(k, flank, patch(side, 0.1, 0.23, 0.87, 0.88), "Plate", 0.023)
        louvres(k, flank, patch(side, 0.21, 0.32, 0.7, 0.45), 6)
        hood = patch(q, -0.06, -0.295, 1.06, 0.03)
        roller(k, p, hood, (0.14, 0.8), 0.41)
        panel(k, flank, patch(side, 0.03, -0.05, 0.99, 0.29), "Charred", 0.012, 0.06, 0.028, 0.23)
        for band in range(3):
            arc = curve(
                [
                    (x - w * 0.94, y - w * 0.12),
                    (x - w * 0.73, y - h * 0.22),
                    (x - w * 0.29, y - h * 0.26),
                    (x, y),
                ]
            )
            rail(
                k,
                flank,
                [(u, v + band * 3.4) for u, v in arc],
                0.034,
                0.025,
                "Brushed" if band == 0 else "Charred",
            )
        for s in (0.04, 0.96):
            rail(k, p, [inside(q, s, 0.04), inside(q, s, 0.93)], 0.015, 0.012)
        panel(k, p, patch(q, 0.07, 0.025, 0.93, 0.53), "Soot", 0.026)
        for s, finish in ((0.31, "Chrome"), (0.5, "Pip red"), (0.69, "Chrome")):
            k.ball(finish, p.at(*inside(q, s, 0.064), 0.054), w * d / 464 * 0.063, 12)
        for c in range(3):
            s = 0.17 + c * 0.22
            panel(
                k,
                p,
                patch(q, s - 0.03, 0.113, s + 0.22, 0.411),
                "Brushed light",
                0.042,
                0.028,
                0.005,
            )
            for j in range(5):
                t = 0.12 + j * 0.056
                color = rng.choice(("Pip amber", "Pip red", "Glow teal", "Key red", "Gold", "Soot"))
                k.slab(
                    "Frosted" if j == 2 else ("Glass" if index % 2 else "Badge dark"),
                    p,
                    patch(q, s, t, s + 0.189, t + 0.055),
                    0.012,
                    0,
                    0.05,
                )
                # Stamped sevens, diamonds and twin cherries on the backlit drums.
                symbol = (index + 2 * c + j) % 3
                if symbol == 0:
                    stamp = [
                        (0.03, 0.009),
                        (0.16, 0.009),
                        (0.09, 0.048),
                        (0.056, 0.048),
                        (0.108, 0.02),
                        (0.03, 0.02),
                    ]
                elif symbol == 1:
                    stamp = [(0.025, 0.027), (0.093, 0.005), (0.16, 0.027), (0.093, 0.049)]
                else:
                    stamp = [(0.04, 0.03), (0.09, 0.005), (0.139, 0.03), (0.09, 0.015)]
                    for dx in (0.049, 0.13):
                        k.ball(
                            "Key red" if j == 2 else "Pip red",
                            p.at(*inside(q, s + dx, t + 0.034), 0.057),
                            0.017,
                            10,
                        )
                k.slab(
                    "Key red" if j == 2 else color,
                    p,
                    [inside(q, s + ds, t + dt) for ds, dt in stamp],
                    0.007,
                    0,
                    0.058,
                )
        for j in range(5):
            a = 0.18 + j * 0.14
            k.slab("Pip gold", p, patch(q, a, 0.44, a + 0.078, 0.454), 0.01, 0, 0.042)
        for t in (0.57, 0.79):
            panel(k, p, patch(q, 0.16, t, 0.84, t + 0.135), "Charred", 0.013)
            panel(k, p, patch(q, 0.21, t + 0.014, 0.79, t + 0.114), "Plate", 0.035)
        rail(
            k,
            p,
            [inside(q, 0.95, 0.45), inside(q, 1.1, 0.4), inside(q, 1.12, 0.19)],
            0.014,
            0.061,
        )
        k.ball("Key red", p.at(*inside(q, 1.12, 0.19), 0.061), 0.039, 12)


def hull(k):
    k.group = "Observation ports"
    rng = Random(209)
    far = facing(85)
    for _ in range(550):
        x, y = rng.uniform(-175, 820), rng.uniform(105, 204)
        r = rng.choice((0.17, 0.23, 0.32, 0.49))
        k.slab(rng.choice(("Star dim", "Star dim", "Star")), far, rect(x, y, r, r), 0.01)
    for x, y, w, h, d, dy in (
        (-178, 138, 293, 93, 9, -18),
        (107, 120, 110, 85, 11, -11),
        (208, 107, 150, 80, 12, -1),
        (352, 106, 42, 79, 12, 1),
        (388, 106, 121, 85, 12, 7),
        (637, 121, 208, 110, 10, 24),
    ):
        q = [(x, y), (x + w, y + dy), (x + w - 6, y + dy + h), (x + 3, y + h)]
        p = through((*q[0], d), (*q[1], d + (-1 if x > 350 else 1)), (*q[3], d))
        panel(k, p, patch(q, -0.055, 0.7, 1.06, 1.87), "Brushed dark", 0, 0.33, 0.02)
        if w > 112:
            for a, b, finish, lift in (
                (-0.09, 0.07, "Plate", 0.03),
                (0.06, 0.12, "Gunmetal", 0.065),
                (0.11, 0.16, "Brushed", 0.093),
                (0.15, 0.16, "Charred", 0.11),
            ):
                k.frame(
                    finish,
                    p,
                    rounded(patch(q, a, a, 1 - a, 0.95 - a), 0.16),
                    rounded(patch(q, b, b, 1 - b, 0.95 - b), 0.16),
                    0.15,
                    0.009,
                    lift,
                )
            for s in (0.115, 0.845):
                for t in (0.2, 0.61):
                    k.slab(
                        "Glow teal",
                        p,
                        patch(q, s, t, s + 0.025, t + 0.116),
                        0.02,
                        0.006,
                        0.12,
                    )
            for i in range(3):
                panel(
                    k,
                    p,
                    patch(q, 0.22 + i * 0.22, 0.84, 0.4 + i * 0.22, 0.93),
                    "Charred",
                    0.081,
                )
        else:
            panel(k, p, q, "Plate", 0, 0.4, 0.023)
            panel(k, p, patch(q, 0.13, 0.22, 0.89, 0.84), "Brushed", 0.038)
            panel(k, p, patch(q, 0.22, 0.32, 0.8, 0.73), "Ash dark", 0.065)
            for i in range(4):
                s = 0.28 + i * 0.13
                k.slab("Pip amber", p, patch(q, s, 0.68, s + 0.045, 0.7), 0.01, 0, 0.078)
            k.ball("Pip red", p.at(*inside(q, 0.54, 0.27), 0.075), 0.045)
            louvres(k, p, patch(q, 0.16, 0.055, 0.85, 0.18), 5)
    k.group = "Ship bay"
    q = BAY
    p = facing(10.7)
    panel(k, p, patch(q, -0.04, -0.1, 1.08, 1.57), "Plate", 0, 0.6, 0.025)
    for inset, finish, lift in (
        (0.05, "Charred", 0.03),
        (0.094, "Gunmetal", 0.067),
        (0.134, "Soot", 0.105),
        (0.171, "Brushed dark", 0.14),
        (0.21, "Door grey", 0.16),
    ):
        panel(
            k,
            p,
            patch(q, inset, 0.16 + inset, 1 - inset, 1.04),
            finish,
            lift,
            0.055,
            0.014,
            0.13,
        )
    for j in range(3):
        y = 163 + j * 6
        for sign in (-1, 1):
            k.slab(
                "Hazard faded",
                p,
                [
                    (568, y + 10),
                    (568 + sign * 25, y - 2),
                    (568 + sign * 25, y + 1),
                    (568, y + 14),
                ],
                0.01,
                0,
                0.17,
            )
    rail(k, p, [(569, 149), (565, 212)], 0.015, 0.184, "Plate")
    panel(k, p, patch(q, 0.32, 0.3, 0.69, 0.339), "Glow green", 0.19)
    for i in range(2):
        panel(k, p, rect(493 + i * 9, 167, 6, 14), "Brushed", 0.1)
        k.ball("Pip red", p.at(496 + i * 9, 171, 0.11), 0.024)


def promenade(k):
    k.group = "Gallery"
    outline = curve(
        [
            (-194, 365),
            (-12, 302),
            (158, 226),
            (309, 192),
            (394, 196),
            (621, 235),
            (825, 259),
        ]
    )

    # Continuous raised apron below the rail, tiled along its length.
    def at(u, v):
        return point(u, v, 10.1 - abs(u - 336) * 0.007)

    upper = [at(u, v) for u, v in outline]
    low = [at(u, v + 90) for u, v in outline]
    k.skin("Charred", upper, low, (0, 0.32, 0), 0.012)
    for i, (a, b) in enumerate(zip(outline, outline[1:])):
        p = through((*a, upper[i][1]), (*b, upper[i + 1][1]), (a[0], a[1] + 90, upper[i][1]))
        q = [a, b, (b[0], b[1] + 90), (a[0], a[1] + 90)]
        panel(
            k,
            p,
            patch(q, 0.012, 0.12, 0.99, 0.98),
            "Brushed dark",
            0.013,
            0.062,
            0.01,
            0.025,
        )
        panel(k, p, patch(q, 0.06, -0.012, 0.94, 0.083), "Gunmetal", 0.03, 0.042, 0.01)
        panel(k, p, patch(q, 0.18, 0.018, 0.8, 0.052), "Guide", 0.057, 0.02, 0.009)
        if i % 2:
            rivets(
                k,
                "Chrome",
                p,
                inside(q, 0.08, 0.19),
                inside(q, 0.08, 0.87),
                4,
                0.018,
                0.028,
            )
    for offset, r, finish in (
        (-27, 0.05, "Polished"),
        (-23, 0.028, "Charred"),
        (9, 0.025, "Chrome"),
    ):
        for section in (outline[:26], outline[30:]):
            k.tube(finish, [at(u, v + offset) for u, v in section], r)
    for i in range(0, len(outline) - 2, 2):
        if 24 <= i <= 30:
            continue
        a, c = outline[i], outline[i + 2]
        k.tube(
            "Gunmetal",
            [
                at(u, v - 27 + 24 * t)
                for (u, v), t in (
                    (a, 0),
                    (blend(a, c, 0.38), 1),
                    (blend(a, c, 0.62), 1),
                    (c, 0),
                )
            ],
            0.054,
        )
    k.group = "Lower landing"
    # Trim the raised landing to the diagonal stair and the feet of the CRT bays.
    deck = through((204, 382, 4.21), (420, 454, 3.64), (150, 480, 3.0))
    for i in range(-3, 6):
        for j in range(-3, 6):
            u, v = 204 + 82 * i - 67 * j, 382 + 27 * i + 45 * j
            tile = [(u, v), (u + 81, v + 26.7), (u + 15, v + 71), (u - 66, v + 44.3)]
            tile = clip(clip(tile, 0.54, 1, 487), -0.33, 1, 315)
            if len(tile) >= 3 and min(y for x, y in tile) < 510:
                k.slab("Slate" if (i + j) % 4 else "Navy panel", deck, tile, 0.08, 0.005)
                if len(tile) == 4:
                    k.frame(
                        "Gunmetal",
                        deck,
                        patch(tile, 0.016, 0.016, 0.984, 0.984),
                        patch(tile, 0.024, 0.024, 0.976, 0.976),
                        0.003,
                        0,
                        0.002,
                    )
    # The forward sill supports the pedestal where the floor drops away.
    k.slab("Charred", facing(4.49), [(210, 349), (442, 409), (421, 457), (204, 390)], 0.62, 0.023)
    k.box("Plate", (-0.1, 4.7, 0.37), (1.95, 0.67, 0.79), 0.035, -0.28)
    k.box("Charred", (0, 6, -0.13), (24, 15, 0.24))
    for i in range(-10, 11):
        for j in range(-6, 8):
            k.box(
                "Navy panel" if (i + j) % 3 else "Slate",
                (0.96 * i + 0.7 * j, 5.4 + 0.7 * i - 0.96 * j, -0.04),
                (1.18, 1.18, 0.08),
                0.008,
                0.63,
            )
    # Stairwell walls, descending flight and parallel steel nosings.
    k.group = "Port stair"
    p = facing(5.45)
    for side in (
        [(-185, 439), (127, 319), (166, 392), (-185, 579)],
        [(126, 320), (215, 283), (224, 359), (161, 396)],
    ):
        panel(k, p, side, "Brushed dark", 0, 0.27, 0.012, 0.03)
    rail(
        k,
        p,
        curve([(-185, 437), (4, 367), (122, 322), (132, 327), (164, 393)]),
        0.039,
        0.065,
    )
    panel(k, p, [(-165, 416), (84, 337), (88, 419), (-165, 560)], "Gunmetal", 0.028, 0.04, 0.014, 0.03)
    for t in range(4):
        rail(k, p, [(-165, 438 + t * 20), (77, 351 + t * 20)], 0.009, 0.041, "Charred")
    k.slab("Charred", facing(5.13), [(161, 378), (211, 354), (207, 409), (169, 428)], 0.21, 0.012)
    for i in range(10):
        a, b = i / 10, (i + 1) / 10
        q = [
            blend((128, 320), (167, 396), a),
            blend((165, 304), (205, 378), a),
            blend((165, 304), (205, 378), b),
            blend((128, 320), (167, 396), b),
        ]
        step = facing(5.31 - i * 0.052)
        k.slab("Charred", step, q, 0.14, 0.006)
        k.slab("Brushed", step, patch(q, 0, 0, 1, 0.29), 0.045, 0.008, 0.015)
    k.group = "Aft stair"
    for i in range(13):
        q = rect(446 - i * 1.7, 204 + i * 4.63, 31, 5)
        step = facing(9.39 - i * 0.094)
        k.slab("Charred", step, q, 0.18, 0.01)
        k.slab("Brushed", step, patch(q, 0, 0, 1, 0.25), 0.09, 0.006, 0.018)
    for x in (443, 478):
        k.tube(
            "Polished",
            [
                point(x, 204, 9.4),
                point(x, 184, 9.4),
                point(x - 22, 246, 8.2),
                point(x - 22, 268, 8.2),
            ],
            0.025,
        )
    k.tube(
        "Polished",
        [at(*outline[25]), at(outline[25][0], outline[25][1] - 27), point(444, 184, 9.4)],
        0.042,
    )
    k.group = "Mezzanine rail"
    for path, d in (
        ([(178, 304), (205, 313)], 5.39),
        ([(420, 370), (536, 402), (618, 413), (762, 393)], 4.74),
    ):
        edge = curve(path)
        k.skin(
            "Plate",
            [point(u, v, d) for u, v in edge],
            [point(u, v + 112, d) for u, v in edge],
            (0, 0.36, 0),
            0.012,
        )
        p = facing(d)
        for i in range(0, len(edge) - 2, 3):
            a, b = edge[i], edge[i + 3]
            q = [a, b, (b[0], b[1] + 94), (a[0], a[1] + 94)]
            panel(k, p, patch(q, 0.02, 0.16, 0.98, 1), "Gunmetal", 0.014)
            panel(k, p, patch(q, 0.07, -0.04, 0.93, 0.109), "Charred", 0.018)
            panel(k, p, patch(q, 0.13, 0.002, 0.87, 0.069), "Guide", 0.034)
            rail(
                k,
                p,
                [
                    inside(q, 0, -0.5),
                    inside(q, 0.35, -0.09),
                    inside(q, 0.65, -0.09),
                    inside(q, 1, -0.5),
                ],
                0.031,
                0.022,
                "Charred",
            )
        rail(k, p, [(u, v - 48) for u, v in edge], 0.031, 0.038, "Polished")
        rail(k, p, [(u, v - 52) for u, v in edge], 0.012, 0.038, "Chrome")


def display_plane(i):
    a, b, _, c = MARQUEES[i]
    return through((*a, 5.84), (*b, 5.84 + (1.5 - i) * 0.19), (*c, 6.18))


def canopy(k):
    k.group = "Crown"
    p = facing(8.7)
    panel(k, p, rect(-230, -235, 1130, 347), "Ash dark", 0, 0.6, 0.025)
    for x in range(-220, 865, 98):
        panel(
            k,
            p,
            [(x, -80), (x + 95, -80), (x + 78, 96), (x - 14, 96)],
            "Plate",
            0.028,
            0.1,
            0.013,
        )
    path = curve([(-208, 148), (22, 101), (302, 81), (552, 85), (812, 109)])
    for top, low, finish, lift in (
        (-12, 37, "Charred", 0.17),
        (-2, 3, "Ruby", 0.21),
        (6, 22, "Brushed", 0.24),
        (24, 32, "Chrome", 0.19),
    ):
        k.skin(
            finish,
            [p.at(u, v + top, lift) for u, v in path],
            [p.at(u, v + low, lift) for u, v in path],
            (0, 0.45, 0),
            0.014,
        )
    for i, q in enumerate(MARQUEES):
        k.group = f"Suspended display {i + 1}"
        p = display_plane(i)
        for s in (0.21, 0.79):
            x, y = inside(q, s, 0)
            rail(k, p, [(x, y - 72), (x, y)], 0.092, -0.23, "Gunmetal")
            rail(k, p, [(x, y - 21), (x, y - 11)], 0.13, -0.23, "Brushed")
        if i == 3:
            cabinet(k, p, q, (0.1, 0.19), 0.49, "Brushed dark", "Chrome", 0.09)
            continue
        panel(k, p, patch(q, -0.11, -0.23, 1.11, 1.21), "Brushed dark", 0, 0.53, 0.036)
        for margin, finish, lift in (
            (0.086, "Brushed", 0.04),
            (0.05, "Charred", 0.07),
            (0.018, "Gunmetal", 0.08),
        ):
            k.frame(
                finish,
                p,
                rounded(patch(q, -margin, -margin * 1.7, 1 + margin, 1 + margin * 1.7), 0.06),
                rounded(q, 0.06),
                0.1,
                0.01,
                lift,
            )
        panel(k, p, q, "Chart well", 0.025)
        if i == 2:
            for j in range(8):
                a = j * pi / 4
                k.slab(
                    "Winner",
                    p,
                    [
                        inside(q, 0.5 + 0.475 * cos(a + b), 0.5 + 0.475 * sin(a + b))
                        for b in (-0.19, 0.19)
                    ]
                    + [inside(q, 0.5 + 0.2 * cos(a), 0.5 + 0.2 * sin(a))],
                    0.012,
                    0,
                    0.046,
                )
            panel(k, p, patch(q, 0.06, 0.33, 0.94, 0.7), "Gunmetal", 0.057)
        elif i == 0:
            for j in range(12):
                s = 0.04 + j * 0.08
                for t in (0.13, 0.87):
                    k.ball("Glow green", p.at(*inside(q, s, t), 0.046), 0.017, 10)
        else:
            for t in (0.08, 0.49, 0.93):
                k.slab("Arcade", p, patch(q, 0.13, t, 0.87, t + 0.013), 0.008, 0, 0.046)
        for j in range(24):
            t = 0.015 + j * 0.041
            k.slab("Soot", p, patch(q, 0.015, t, 0.985, t + 0.008), 0.004, 0, 0.107)
        rivets(
            k,
            "Polished",
            p,
            inside(q, -0.048, -0.089),
            inside(q, 1.048, -0.089),
            5,
            0.017,
            0.077,
        )


def casino():
    kit = Set()
    for build in (hull, promenade, slots, canopy, console, chart):
        build(kit)
    return kit

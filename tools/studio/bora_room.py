"""Bora starbase control room. An original ironwork set for a fixed camera.

The rebel station keeps the layout that players know: a riveted projector
saucer over an amber chart column, a salvaged command podium on a round deck,
open service pits with worn hazard paint and slit ports in a dark, oily hull.
Every part is modeled here, and no retail artwork is used.
"""

from math import cos, pi, sin, tau
from random import Random

from .concourse import cabinet
from .sightline import (
    FLOOR,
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
    upright,
)

# Corners of the live glass, clockwise from the top left, in the 640 by 480
# station layout. Each display stays dark until the game draws on it.
SCREENS = {
    "News": ((213, 13), (245, 6), (251, 33), (221, 40)),
    "Pilot": ((209, 232), (246, 233), (243, 266), (208, 266)),
    "Map": ((401, 235), (431, 235), (433, 268), (404, 269)),
    "Contracts": ((334, 284), (368, 281), (386, 317), (337, 324)),
}
# A small tube on the podium glows with static. The game never draws on it.
RELAY = ((250, 301), (272, 306), (266, 326), (245, 319))
SIGNS = ()

# The saucer, the chart column and the dish share one axis, ahead of the deck center.
AXIS = (0.06, 6.1)
DECK = (0.03, 7.4)
APRON = through((100, 300, 12.6), (500, 300, 12.6), (320, 252, 17.0))


def ground(u, v, lift=0.0):
    """The deck is level around the podium and climbs toward the hull."""
    return (APRON if v < 300 else FLOOR).at(u, v, lift)


def span(a, b, c):
    """A plane through three positions in metres."""
    return Plane(a, cross(add(b, a, -1), add(c, a, -1)))


HULL = {
    "Port hull": upright(ground(0, 268), ground(112, 256)),
    "Port bay": upright(ground(112, 256), ground(262, 249)),
    "Starboard bay": upright(ground(262, 249), ground(500, 250)),
    "Starboard hull": upright(ground(500, 250), ground(640, 262)),
}
PORT, BAY, REAR, STAR = HULL.values()
TOP = through((245, 345, 4.95), (400, 345, 4.95), (320, 300, 6.6))


def tiles(k, rng, finishes, low, high, count, thick=0.04, fill=1.0, start=0.0, end=tau, gap=0.012, rows=1):
    """Uneven riveted plates over one conical step of the saucer."""
    for row in range(rows):
        a, b = blend(low, high, row / rows + 0.02), blend(low, high, (row + 1) / rows - 0.02)
        turn = start + rng.uniform(0, 0.2)
        while turn < end - 0.02:
            step = min((end - start) / count * rng.uniform(0.5, 1.6), end - turn)
            if rng.random() < fill and step > 0.03:
                lift = rng.choice((0.0, 0.012, 0.028))
                section = [
                    (a[0], a[1] - thick - lift),
                    (b[0], b[1] - thick - lift),
                    (b[0], b[1] + 0.02),
                    (a[0], a[1] + 0.02),
                ]
                n = max(2, int(step * 14))
                k.arc(rng.choice(finishes), AXIS, section, turn + gap, turn + step - gap, n, 0.006)
            turn += step


def saucer(k):
    """A stepped projector cone hangs over the podium."""
    rng = Random(18)
    k.group = "Projector saucer"
    # Cone, smooth collar, instrument ring and outer rim, from the lamp outward.
    cone, collar, ring, rim = (
        ((0.8, 3.78), (1.36, 4.1)),
        ((1.38, 4.08), (1.52, 4.15)),
        ((1.54, 4.17), (2.1, 4.5)),
        ((2.14, 4.52), (2.66, 4.5)),
    )
    for low, high in (cone, collar, ring, rim):
        section = [low, high, (high[0], high[1] + 0.4), (low[0], low[1] + 0.4)]
        k.arc("Oil black", AXIS, section, 0, tau, 96)
    pale = ("Rust plate", "Rust plate", "Rust bone", "Rust panel")
    tiles(k, rng, ("Rust brown", "Rust brown", "Rust brown", "Rust red"), *cone, 22, 0.03, 1.0, gap=0.005)
    tiles(k, rng, ("Rust bone", "Rust plate"), *collar, 7, 0.03, 1.0, gap=0.004)
    tiles(k, rng, pale, *ring, 15, 0.03, 1.0, gap=0.007)
    tiles(k, rng, ("Olive rim", "Olive rim", "Rust panel"), *rim, 9, 0.02, 1.0, gap=0.004)
    k.arc("Olive rim", AXIS, [(2.62, 4.45), (2.7, 4.45), (2.74, 4.75), (2.62, 4.75)], 0, tau, 96, 0.02)
    k.arc("Rust bone", AXIS, [(1.36, 4.03), (1.4, 4.03), (1.4, 4.2), (1.36, 4.2)], 0, tau, 96, 0.012)
    k.arc("Rust plate", AXIS, [(0.79, 3.72), (0.84, 3.72), (0.86, 3.86), (0.79, 3.86)], 0, tau, 96, 0.012)

    def shelf(step, t, a0, a1, w, tone, drop=0.045):
        """One raised or sunken detail that follows the curve of a step."""
        p, q = blend(step[0], step[1], t), blend(step[0], step[1], min(1, t + w))
        section = [(p[0], p[1] - drop), (q[0], q[1] - drop), (q[0], q[1]), (p[0], p[1])]
        k.arc(tone, AXIS, section, a0, a1, max(2, int((a1 - a0) * 16)), 0.005)

    k.group = "Saucer details"
    for i in range(46):
        # Radial spars, seams and conduit on the hot cone.
        a, t = rng.uniform(0, tau), rng.uniform(0, 0.55)
        shelf(
            cone,
            t,
            a,
            a + rng.uniform(0.008, 0.02),
            rng.uniform(0.2, 0.55),
            rng.choice(("Rust dark", "Rust plate", "Oil black")),
        )
    for i in range(34):
        a = rng.uniform(0, tau)
        shelf(
            cone,
            rng.uniform(0.05, 0.9),
            a,
            a + rng.uniform(0.06, 0.26),
            0.025,
            rng.choice(("Oil black", "Rust dark", "Rust plate")),
        )
    for i in range(17):
        # Recessed service panels with raised borders on the instrument ring.
        a = tau * (i + rng.uniform(0.1, 0.3)) / 17
        w, t = rng.uniform(0.17, 0.27), rng.uniform(0.12, 0.3)
        shelf(ring, t, a, a + w, 0.5, "Rust panel", 0.05)
        shelf(
            ring,
            t + 0.05,
            a + 0.012,
            a + w - 0.012,
            0.4,
            rng.choice(("Rust red", "Rust brown", "Rust brown", "Rust dark")),
            0.055,
        )
        for j in range(rng.randrange(1, 4)):
            b = a + 0.02 + j * 0.045
            shelf(
                ring,
                t + 0.1,
                b,
                b + 0.03,
                rng.uniform(0.08, 0.26),
                rng.choice(("Oil black", "Rust plate", "Rust panel")),
                0.066,
            )
        shelf(ring, 0.0, a - 0.05, a - 0.038, 1.0, "Oil black", 0.052)
    for i in range(24):
        a = rng.uniform(0, tau)
        shelf(
            rim,
            rng.uniform(0.1, 0.7),
            a,
            a + rng.uniform(0.04, 0.12),
            rng.uniform(0.05, 0.2),
            rng.choice(("Olive wall", "Rust panel", "Oil black")),
        )
    for i in range(48):
        a = tau * i / 48
        k.ball("Gunmetal", (AXIS[0] + 1.45 * cos(a), AXIS[1] + 1.45 * sin(a), 4.075), 0.01, 8)
    k.group = "Saucer lamps"
    for u, v, tilt, d in ((232, 101, 0.42, 6.2), (425, 92, -0.55, 5.85)):
        # Red heat shows between the slats of a vent.
        plane = facing(d)
        c, s = cos(tilt), sin(tilt)
        vent = [
            (u + x * c - y * s, v + x * s + y * c) for x, y in ((-9, -3.6), (9, -3.6), (9, 3.6), (-9, 3.6))
        ]
        k.slab("Rust dark", plane, shrink(vent, -1.4), 0.12, 0.015, -0.01)
        k.slab("Ember deep", plane, vent, 0.01, 0, 0.004)
        k.stripes("Rust dark", plane, vent, 2.4, 0.4, (c + 0.5, s), 0.012)
    for u, v in ((263, 118), (282, 105)):
        k.ball("Ember deep", point(u, v, 5.3), 0.018, 12)
    # A lit green slot faces the podium from the cone.
    slot = through((360, 45, 4.55), (416, 54, 4.5), (362, 58, 4.65))
    k.slab("Rust plate", slot, [(358, 39), (418, 50), (406, 64), (360, 58)], 0.2, 0.02)
    k.slab("Oil black", slot, [(368, 44), (413, 51), (404, 61), (368, 55)], 0.02, 0, 0.006)
    k.slab("Glow bottle", slot, [(376, 46), (410, 51.4), (404, 58), (374, 54)], 0.02, 0.004, 0.01)
    k.slab("Glow lime", slot, [(367.6, 44.4), (376, 45.6), (374, 55), (367, 53)], 0.05, 0.015, 0.03)


def news(k):
    k.group = "News monitor"
    board = through((213, 13, 3.72), (245, 6, 3.62), (221, 40, 3.84))
    hood = [(208, 12), (247, 1), (255, 35), (219, 45)]
    k.slab("Rust plate", board, hood, 0.6, 0.018)
    side = span(board.at(247, 1), board.at(255, 35), add(board.at(255, 35), board.normal, -0.5))
    k.slab("Oil black", side, [(247, 1), (262, 0), (274, 40), (274, 48), (255, 35)], 0.02)
    base = span(board.at(219, 45), board.at(255, 35), add(board.at(255, 35), board.normal, -0.5))
    k.slab("Rust ochre", base, [(219, 45), (255, 35), (274, 48.6), (240, 57)], 0.04, 0.012)
    cabinet(k, board.shifted(0.03), SCREENS["News"], (0.07, 0.07), 0.08, "Rust bone", "Gunmetal", 0.03)
    k.tube("Cable tan", [board.at(u, v, -0.12) for u, v in ((206, 10), (198, 12), (196, 17))], 0.025, 10)


def chart(k):
    """Amber light stands between the emitter and a polished dish."""
    k.group = "Chart column"
    x, y = AXIS
    for i in range(6):
        r = 0.76 * (i + 1) / 6
        tone = ("Holo core", "Holo rim", "Holo core", "Holo disc", "Holo core", "Holo disc")[i]
        k.arc(
            tone,
            AXIS,
            [(r - 0.124, 3.71 + 0.01 * (5 - i)), (r, 3.71 + 0.01 * (5 - i)), (r, 3.79), (r - 0.124, 3.79)],
            0,
            tau,
            72,
        )
    k.arc("Holo disc", AXIS, [(0.74, 3.69), (0.79, 3.69), (0.79, 3.73), (0.74, 3.73)], 0, tau, 96)
    k.lathe("Holo veil", (x, y, 0), "z", [(2.02, 0.7), (3.7, 0.74)], 96, 0, False)
    k.lathe("Holo veil", (x, y, 0), "z", [(2.02, 0.5), (3.7, 0.52)], 96, 0, False)
    for i in range(9):
        z = 2.2 + i * 0.17
        k.arc("Holo thread", AXIS, [(0.7, z), (0.703, z), (0.703, z + 0.002), (0.7, z + 0.002)], 0, tau, 72)
    # Projected worlds: thin meridians and parallels on nested spheres.
    for u, v, r in (
        (343, 149, 15),
        (357, 173, 15.6),
        (341, 201, 18),
        (312, 151, 8),
        (300, 197, 6),
        (307, 207, 9),
        (326, 220, 5),
        (328, 152, 9),
    ):
        plane = facing(AXIS[1] - 0.3)
        for squash in (1, 0.55, 0.12):
            loop = [(u + r * squash * cos(tau * i / 36), v + r * sin(tau * i / 36)) for i in range(37)]
            k.tube("Holo line", [plane.at(*p) for p in loop], 0.0035, 6)
        for t in (-0.55, 0, 0.55):
            w = r * (1 - t * t) ** 0.5
            k.tube("Holo line", [plane.at(u - w, v + t * r), plane.at(u + w, v + t * r)], 0.003, 6)
    ring = [(323 + 52 * cos(tau * i / 60), 183 + 54 * sin(tau * i / 60)) for i in range(61)]
    k.tube("Holo thread", [facing(AXIS[1]).at(*p) for p in ring], 0.005, 6)
    ring = [(323 + 34 * cos(tau * i / 60), 183 + 54 * sin(tau * i / 60)) for i in range(61)]
    k.tube("Holo thread", [facing(AXIS[1]).at(*p) for p in ring], 0.004, 6)


def hull(k):
    """Oil-dark plating with slit ports, girders and a sealed door."""
    rng = Random(77)
    slits = {
        "Port hull": [(-160, 146), (110, 166), (107, 173), (99, 180), (-160, 172)],
        "Port bay": [(178, 171), (252, 173), (252, 183.4), (169, 181.6), (171, 176)],
        "Starboard bay": [(388, 173), (436, 172), (440, 176), (442.4, 182.4), (388, 183.6)],
        "Starboard hull": [(500, 169), (800, 146), (800, 166), (510, 181.4), (504, 177)],
    }
    edges = {
        "Port hull": (-160, 113),
        "Port bay": (111, 263),
        "Starboard bay": (261, 501),
        "Starboard hull": (499, 800),
    }
    for name, plane in HULL.items():
        k.group = name
        slit, (u0, u1) = slits[name], edges[name]
        v0 = sum(p[1] for p in slit[:2]) / 2
        top = [(u0, -60), (u1, -60), (u1, slit[1][1]), slit[1], slit[0], (u0, slit[0][1])]
        k.slab("Olive wall", plane, top, 0.3)
        k.slab(
            "Olive wall",
            plane,
            [(u0, slit[-1][1]), *reversed(slit[2:]), (u1, slit[2][1]), (u1, 320), (u0, 320)],
            0.3,
        )
        for a, b in ((slit[0], (u0, slit[0][1])), (slit[1], (u1, slit[1][1]))):
            if abs(a[0] - b[0]) > 1:
                k.slab("Olive wall", plane, [a, b, (b[0], b[1] + 18), (a[0], a[1] + 18)], 0.3)
        k.frame(
            "Oil black",
            plane,
            [blend(p, (sum(q[0] for q in slit) / len(slit), v0 + 7), -0.05) for p in slit],
            slit,
            0.2,
            0.01,
            0.03,
        )
        # Lapped plates and conduit strips.
        for _ in range(26):
            u, v = rng.uniform(u0, u1 - 10), rng.choice((rng.uniform(96, 150), rng.uniform(188, 245)))
            w, h = rng.choice(((22, 9), (9, 18), (34, 5), (14, 14), (18, 3)))
            quad = [(u, v), (min(u + w, u1), v), (min(u + w, u1), v + h), (u, v + h)]
            if quad[1][0] - u > 3:
                k.slab(
                    rng.choice(("Olive wall", "Olive dark", "Olive light", "Rust dark")),
                    plane,
                    quad,
                    0.06,
                    0.02,
                    rng.uniform(0.03, 0.12),
                )
        sill = [(u0, slit[-1][1] + 3), (u1, slit[2][1] + 3)]
        k.slab("Olive light", plane, [*sill, add(sill[1], (0, 11)), add(sill[0], (0, 13))], 0.14, 0.03, 0.12)
    k.group = "Port sign"
    k.slab("Rust plate", PORT, [(5, 218), (36, 218), (38.6, 262), (9, 265)], 0.1, 0.03, 0.1)
    k.slab("Duct", PORT, [(12, 224), (28, 224), (24, 239), (16, 239)], 0.03, 0.01, 0.14)
    k.slab("Duct", PORT, [(18, 245), (27, 245), (32, 257), (15, 260)], 0.03, 0.01, 0.14)
    k.slab("Rust dark", PORT, [(8, 203), (34, 203), (34, 206), (8, 206)], 0.3, 0.03, 0.2)
    k.slab("Beacon amber", PORT, [(15, 207), (29, 207), (29, 211.6), (15, 211.6)], 0.1, 0.03, 0.2)
    k.group = "Starboard door"
    door = [(559, 208), (740, 200), (740, 274), (556, 254)]
    k.slab("Ochre worn", STAR, door, 0.12, 0.02, 0.06)
    k.slab("Rust door", STAR, shrink(door, 2.0), 0.1, 0.02, 0.1)
    for u in range(566, 736, 9):
        k.slab(
            "Oil black",
            STAR,
            [(u, 211), (u + 0.7, 211), (u + 0.7, 257 + (u - 566) * 0.08), (u, 257 + (u - 566) * 0.08)],
            0.01,
            0,
            0.103,
        )
    k.stripes("Ochre worn", STAR, [(580, 220), (636, 218), (610, 246)], 13, 0.45, (1, 0.9), 0.108)
    k.slab("Olive dark", STAR, [(568, 192), (650, 190), (650, 206), (568, 207)], 0.2, 0.03, 0.16)
    k.slab("Lime tube", STAR, [(574, 196), (644, 194.6), (644, 201), (574, 202.4)], 0.1, 0.03, 0.26)
    k.group = "Hull recesses"
    for plane, quad in (
        (PORT, [(70, 197), (106, 197), (98, 250), (82, 254)]),
        (STAR, [(502, 197), (534, 197), (518, 248), (509, 248)]),
        (BAY, [(140, 152), (156, 152), (154, 164), (142, 164)]),
    ):
        k.slab("Void", plane, quad, 0.02, 0, 0.27)
    seal = [(184, 206), (190, 202), (248, 202), (253, 207), (253, 250), (184, 250)]
    k.frame("Olive light", BAY, seal, shrink(seal, 1.2), 0.06, 0.01, 0.14)
    seal = [(385, 206), (390, 202), (420, 202), (424, 207), (424, 250), (385, 250)]
    k.frame("Olive light", REAR, seal, shrink(seal, 1.2), 0.06, 0.01, 0.14)


def girders(k):
    """Beams, ducts and slack cable crowd the space under the roof."""
    rng = Random(40)
    k.group = "Roof plating"
    k.slab(
        "Oil black",
        facing(12.2),
        [(-200, -80), (840, -80), (840, 96), (560, 128), (320, 134), (80, 128), (-200, 96)],
        0.1,
    )
    for tone, d, quad in (
        ("Olive wall", 10.6, [(-160, 60), (0, 70), (78, 52), (94, 60), (84, 68), (0, 82), (-160, 84)]),
        ("Slate worn", 11.2, [(-160, -4), (0, 6), (50, 4), (58, 24), (0, 30), (-160, 24)]),
        ("Olive dark", 11.0, [(56, -20), (96, -20), (92, 50), (80, 54)]),
        ("Olive wall", 9.7, [(84, 64), (98, 50), (128, 62), (240, 102), (238, 113), (188, 110), (112, 90)]),
        ("Slate worn", 10.9, [(124, 86), (140, 82), (156, 92), (138, 100)]),
        (
            "Olive wall",
            9.8,
            [(392, 118), (432, 100), (524, 62), (552, 66), (548, 80), (450, 114), (424, 124)],
        ),
        ("Olive wall", 10.4, [(543, 62), (588, 20), (598, 30), (556, 70)]),
        ("Olive wall", 10.2, [(548, 64), (640, 88), (800, 120), (800, 132), (640, 97), (546, 80)]),
        ("Slate worn", 11.4, [(600, 14), (640, 12), (690, 16), (640, 34), (590, 30)]),
        ("Olive wall", 11.3, [(-160, 104), (30, 118), (28, 140), (-160, 130)]),
        ("Olive wall", 11.3, [(620, 116), (800, 108), (800, 134), (616, 140)]),
    ):
        k.slab(tone, facing(d), quad, 0.35, 0.03)
    k.group = "Rusted gratings"
    for d, quad in (
        (10.9, [(58, 96), (90, 88), (146, 106), (140, 113), (100, 104)]),
        (11.2, [(200, 118), (262, 120), (262, 130), (200, 126)]),
        (10.9, [(470, 108), (500, 95), (556, 94), (548, 106), (480, 118)]),
        (11.4, [(614, 30), (650, 16), (720, 18), (720, 42), (626, 38)]),
        (11.3, [(382, 122), (420, 118), (420, 127), (382, 128)]),
    ):
        plane = facing(d)
        k.slab("Mesh rust", plane, quad, 0.05)
        a = min(p[0] for p in quad)
        b = max(p[0] for p in quad)
        k.stripes("Oil black", plane, quad, 3.4, 0.45, (1, 0.8), 0.01)
        k.stripes("Oil black", plane, quad, 3.4, 0.3, (1, -0.8), 0.012)
        k.tube("Olive dark", [plane.at(a, quad[0][1], 0.05), plane.at(b, quad[2][1], 0.05)], 0.05, 8)
    k.group = "Air ducts"
    for d, path, r in (
        (9.9, [(-160, 84), (44, 102), (70, 105), (140, 118)], 0.115),
        (10.4, [(202, 132), (290, 139)], 0.085),
        (10.4, [(352, 139), (420, 135)], 0.08),
        (9.9, [(480, 126), (574, 108), (800, 74)], 0.115),
    ):
        plane = facing(d)
        k.tube("Duct", [plane.at(*p) for p in path], r, 28)
        # Swaged couplings hold the sections together.
        for a, b in zip(path, path[1:]):
            length = abs(b[0] - a[0])
            for i in range(max(1, int(length / 34))):
                t = (i + 0.4) / max(1, int(length / 34))
                p, q = blend(a, b, t), blend(a, b, min(1, t + 11 / length))
                k.tube("Duct", [plane.at(*p), plane.at(*q)], r * 1.34, 28)
                k.tube(
                    "Oil black", [plane.at(*blend(p, q, 0.42)), plane.at(*blend(p, q, 0.56))], r * 1.38, 28
                )
    k.group = "Service cables"
    for d, r, tone, ribs, path in (
        (
            8.4,
            0.055,
            "Cable tan",
            0.12,
            [(33, -20), (37, 10), (43, 34), (50, 60), (58, 76), (68, 81), (80, 74), (84, 62)],
        ),
        (8.7, 0.045, "Cable", 0, [(96, -20), (95, 20), (94, 52)]),
        (8.7, 0.03, "Cable", 0, [(33, 0), (32, 70)]),
        (8.7, 0.02, "Cable", 0, [(47, 60), (44, 110), (40, 142)]),
        (
            9.4,
            0.028,
            "Cable tan",
            0,
            [(228, 118), (230, 142), (234, 164), (240, 169), (245, 160), (248, 136)],
        ),
        (8.6, 0.026, "Cable tan", 0, [(498, 98), (497, 130), (501, 152), (509, 162), (518, 154), (520, 140)]),
        (8.5, 0.036, "Cable", 0, [(502, 92), (503, 140), (507, 170), (513, 180), (519, 164), (520, 96)]),
        (8.5, 0.036, "Cable", 0, [(525, 94), (523, 140), (522, 168), (528, 178), (534, 160), (537, 98)]),
        (8.5, 0.036, "Cable", 0, [(528, 94), (530, 124), (526, 146)]),
        (8.5, 0.03, "Cable", 0, [(543, 96), (541, 128), (534, 158)]),
        (8.5, 0.026, "Cable tan", 0, [(533, 118), (528, 140), (524, 150)]),
        (8.3, 0.03, "Cable", 0, [(383, 116), (382, 140), (386, 160)]),
    ):
        line = [facing(d).at(*p, 0.04 * sin(i * 0.4)) for i, p in enumerate(curve(path, 8))]
        k.tube(tone, line, r, 10, ribs)
    # Twin armoured lines arch down the hull on both sides.
    for path in (
        [(214, 112), (192, 126), (171, 147), (154, 171), (142, 197), (132, 226), (128, 254)],
        [(226, 112), (203, 128), (182, 149), (165, 173), (153, 199), (144, 227), (140, 254)],
        [(428, 112), (447, 128), (465, 150), (477, 176), (483, 202), (486, 228), (487, 252)],
        [(440, 112), (459, 128), (477, 150), (488, 176), (494, 202), (497, 228), (498, 252)],
    ):
        line = [facing(11.4).at(*p) for p in curve(path, 6)]
        k.tube("Rust dark", line, 0.12, 14)
        for i in range(2, len(line) - 3, 6):
            k.tube("Rust brown", line[i : i + 3], 0.15, 14)
    k.group = "Roof spots"
    for u, v, d, r in SPOTS:
        x, y, z = point(u, v, d)
        k.lathe(
            "Spot shell", (x, y, z), "z", [(0.0, r * 1.3), (0.03, r * 1.35), (0.1, r * 0.9)], 32, 0, False
        )
        k.drum("Spot lamp", (x, y, z - 0.005), r * 1.1, 0.02, count=32)
    for _ in range(26):
        u, v = rng.choice((rng.uniform(-150, 200), rng.uniform(440, 790))), rng.uniform(84, 150)
        k.box(
            rng.choice(("Olive dark", "Rust dark", "Oil black")),
            point(u, v, 10.9),
            (rng.uniform(0.1, 0.7), 0.2, rng.uniform(0.08, 0.3)),
            0.02,
        )


SPOTS = (
    (98, 65, 8.8, 0.13),
    (117, 77, 8.9, 0.12),
    (199, 107, 9.3, 0.1),
    (221, 111, 9.3, 0.1),
    (410, 114, 9.3, 0.1),
    (432, 109, 9.3, 0.1),
    (517, 83, 8.9, 0.13),
    (538, 73, 8.8, 0.13),
    (584, 8, 8.0, 0.16),
)


def curb(k, outline, holes, pitch=12.0, slant=(1.0, -0.4), rise=0.2):
    """A raised lip in worn yellow around an open pit."""
    outer = [ground(u, v, rise) for u, v in outline]
    inner = [ground(u, v, rise) for u, v in holes]
    down = (0, 0, -rise - 0.05)
    k.skin("Olive wall", outer, inner, down, 0.02)
    for i in range(len(outline) - 1):
        quad = [outline[i], outline[i + 1], holes[i + 1], holes[i]]
        plane = span(outer[i], outer[i + 1], inner[i])
        a, b = slant
        order = (
            quad
            if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(quad, [*quad[1:], quad[0]])) > 0
            else quad[::-1]
        )
        k.stripes("Ochre worn", plane, order, pitch, 0.5, (a, b), 0.012)


def decks(k):
    rng = Random(6)
    k.group = "Round deck"
    k.arc("Deck olive", DECK, [(0, -0.05), (0, 0.03), (3.4, 0.03), (3.4, -0.05)], 0, tau, 96)
    k.arc("Raw steel", DECK, [(3.4, -0.05), (3.4, 0.042), (3.425, 0.042), (3.425, -0.05)], 0, tau, 96, 0.006)
    k.arc("Oil black", DECK, [(3.425, -0.05), (3.425, 0.01), (3.46, 0.01), (3.46, -0.05)], 0, tau, 96)
    for i in range(11):
        a = tau * i / 11 + 0.2
        c, s = cos(a), sin(a)
        k.beam(
            "Oil black",
            (DECK[0] + 1.2 * c, DECK[1] + 1.2 * s, 0.031),
            (DECK[0] + 3.2 * c, DECK[1] + 3.2 * s, 0.031),
            0.014,
            0.006,
        )
    for r0, r1, count in ((1.6, 2.2, 13), (2.22, 2.84, 17), (2.86, 3.37, 21)):
        # Radial tread plates, each worn to its own tone.
        for i in range(count):
            a = tau * (i + 0.5 * (2.1 < r0 < 2.5)) / count
            tone = rng.choice(("Deck olive", "Deck olive", "Deck olive", "Rust scuff", "Deck brown"))
            section = [(r0, 0.03), (r0, 0.038), (r1, 0.038), (r1, 0.03)]
            k.arc(tone, DECK, section, a + 0.004, a + tau / count - 0.004, 8)
    disc = Plane((0, 0, 0.03), (0, 0, 1))
    k.slab("Slate worn", disc, [(182, 465), (210, 437), (308, 456), (308, 520), (170, 520)], 0.02, 0, 0.012)
    for quad in (
        [(214, 443), (246, 449), (240, 458), (204, 452)],
        [(252, 450), (300, 459), (300, 468), (246, 460)],
        [(200, 456), (232, 462), (226, 474), (190, 468)],
        [(240, 464), (300, 474), (300, 490), (232, 482)],
    ):
        k.slab("Slate worn", disc, quad, 0.02, 0.006, 0.02)
    k.slab("Oil black", disc, [(309, 456), (364, 455), (372, 520), (309, 520)], 0.02, 0, 0.012)
    for i in range(5):
        v = 458.5 + i * 7
        for j in range(3):
            u = 311 + j * 19 + (i % 2) * 2
            k.slab(
                "Olive dark", disc, [(u, v), (u + 15, v), (u + 16, v + 4.6), (u, v + 4.6)], 0.04, 0.01, 0.034
            )

    k.group = "Outer deck"
    # The plating has four holes, so it is laid as separate sheets.
    for sheet in (
        [
            (112, 331),
            (170, 312),
            (320, 300),
            (320, 520),
            (-200, 520),
            (-200, 458),
            (0, 452),
            (26, 446),
            (67, 420),
            (89, 361),
        ],
        [(-200, 330), (0, 318), (60, 325), (112, 331), (89, 361), (46, 349), (0, 351), (-200, 356)],
        [
            (320, 300),
            (478, 312),
            (530, 325),
            (546, 350),
            (602, 430),
            (640, 436),
            (840, 470),
            (840, 560),
            (320, 520),
        ],
        [(530, 325), (601, 302), (840, 330), (840, 306), (840, 322), (640, 326), (570, 336), (546, 350)],
    ):
        k.slab("Deck grey", FLOOR, sheet, 0.04, 0, -0.012)
    for sheet in (
        [
            (-200, 298),
            (0, 286),
            (120, 262),
            (192, 300),
            (320, 299.9),
            (320, 251),
            (112, 253),
            (0, 262),
            (-200, 282),
        ],
        [
            (320, 299.9),
            (470, 299.9),
            (456, 280),
            (490, 261),
            (640, 290),
            (840, 318),
            (840, 280),
            (640, 258),
            (500, 249),
            (320, 251),
        ],
    ):
        k.slab("Deck grey", APRON, sheet, 0.04, 0, -0.012)
    for _ in range(46):
        # Patched plates and scrapes on the walkway.
        u, v = rng.uniform(-150, 780), rng.uniform(302, 470)
        w, h = rng.uniform(20, 70), rng.uniform(3, 12)
        if (v > 340 and (u < 100 or u > 540)) or 60 < u < 580 and v > 335 or v < 335 and (u < 170 or u > 470):
            continue
        k.slab(
            rng.choice(("Rust scuff", "Deck grey", "Olive dark")),
            FLOOR,
            [(u, v), (u + w, v + 2), (u + w - 6, v + h), (u - 8, v + h)],
            0.01,
            0,
            0.002,
        )
    k.group = "Worn deck paint"
    for a, b, w in (
        ((-160, 276), (0, 266), 1.6),
        ((0, 266), (64, 260.6), 1.6),
        ((64, 267), (118, 261), 1.2),
        ((118, 260), (156, 280), 2.2),
        ((498, 255), (640, 266), 1.8),
        ((640, 266), (790, 284), 2.0),
        ((560, 254), (640, 260), 1.4),
    ):
        k.slab("Ochre worn", APRON, [a, b, add(b, (0, w)), add(a, (0, w))], 0.004, 0, 0.004)


def pits(k):
    """Violet light leaks up from the decks below."""
    k.group = "Lower deck"
    k.slab(
        "Violet pit",
        Plane((0, 0, -2.6), (0, 0, 1)),
        [(-420, 560), (1060, 560), (900, 330), (-260, 330)],
        0.05,
    )
    low = Plane((0, 0, -0.7), (0, 0, 1))
    k.group = "Port upper pit"
    curb(
        k,
        [
            (-160, 298),
            (0, 284),
            (119, 262),
            (191, 300),
            (170, 313),
            (112, 332),
            (60, 326),
            (0, 318),
            (-160, 316),
        ],
        [
            (-160, 322),
            (0, 299),
            (106, 275),
            (166, 306),
            (160, 309),
            (110, 328),
            (62, 322),
            (3, 313),
            (-160, 324),
        ],
        22,
        (1, 0.2),
        0.12,
    )
    k.slab("Violet pit", low, [(4, 324), (70, 326), (160, 316), (190, 306), (100, 290), (-40, 310)], 0.05)
    for quad, tone, d in (
        ([(62, 294), (102, 277), (110, 300), (72, 306)], "Rust dark", 9.6),
        ([(-20, 306), (60, 296), (62, 312), (-20, 318)], "Olive light", 9.0),
        ([(60, 297), (69, 296), (70, 314), (64, 314)], "Oil black", 8.8),
        ([(102, 276), (110, 277), (113, 300), (107, 301)], "Oil black", 8.9),
    ):
        k.slab(tone, facing(d), quad, 0.12, 0.03)
    k.slab("Olive dark", APRON, [(4, 281), (76, 269), (78, 276), (6, 291)], 0.1, 0.02, 0.2)
    k.slab("Tube", APRON, [(11, 283), (71, 272.4), (71, 276), (11, 287.4)], 0.05, 0.015, 0.26)
    k.slab("Oil black", APRON, [(162, 287), (168, 285), (190, 298), (182, 300)], 0.2, 0.03, 0.2)
    k.group = "Port lower pit"
    curb(
        k,
        [(-160, 340), (0, 346), (46, 349), (89, 361), (78, 392), (67, 420), (26, 446), (0, 453), (-160, 470)],
        [
            (-160, 362),
            (0, 367),
            (40, 371),
            (63, 379),
            (57, 398),
            (48, 408),
            (6, 434),
            (-10, 440),
            (-160, 446),
        ],
        15,
        (0.5, 1),
        0.16,
    )
    for i, (a, b) in enumerate(
        (((-40, 402), (38, 378)), ((-40, 418), (60, 384)), ((-40, 440), (50, 396)), ((38, 364), (38, 392)))
    ):
        k.tube("Oil black", [point(*a, 5.6 + 0.1 * i), point(*b, 6.6 + 0.1 * i)], 0.04, 10)
    k.slab(
        "Rust dark",
        facing(7.0),
        [(-40, 408), (12, 396), (50, 390), (56, 402), (20, 414), (-40, 432)],
        0.4,
        0.05,
    )
    k.tube("Oil black", [point(38, 368, 6.6), point(44, 366, 6.4), point(48, 362, 6.3)], 0.05, 10)
    k.group = "Starboard upper pit"
    curb(
        k,
        [
            (456, 281),
            (491, 260),
            (640, 288),
            (800, 314),
            (800, 324),
            (640, 296),
            (600, 303),
            (531, 326),
            (478, 313),
        ],
        [
            (481, 283),
            (500, 269),
            (640, 300),
            (800, 328),
            (800, 330),
            (640, 304),
            (598, 300),
            (530, 321),
            (481, 310),
        ],
        9,
        (1, 0.5),
        0.12,
    )
    k.slab("Violet pit", low, [(470, 318), (600, 300), (640, 316), (560, 330), (480, 326)], 0.05)
    for quad, tone, d in (
        ([(484, 282), (516, 287), (514, 322), (482, 316)], "Slate worn", 9.8),
        ([(514, 288), (545, 286), (552, 312), (514, 320)], "Navy panel", 9.9),
        ([(484, 281), (512, 274), (546, 285), (516, 289)], "Olive light", 9.7),
        ([(546, 284), (600, 298), (556, 314)], "Violet pit", 10.6),
    ):
        k.slab(tone, facing(d), quad, 0.12, 0.03)
    k.tube(
        "Oil black",
        [facing(9.5).at(*p) for p in curve([(556, 300), (560, 308), (570, 306), (580, 296)], 5)],
        0.035,
        8,
    )
    k.slab("Olive dark", APRON, [(526, 264), (590, 275), (590, 282), (526, 271)], 0.1, 0.02, 0.2)
    k.slab("Tube", APRON, [(532, 266.4), (584, 275.6), (584, 279.4), (532, 270.4)], 0.05, 0.015, 0.26)
    k.slab("Rust bone", APRON, [(590, 275.6), (800, 311), (800, 313), (590, 277.4)], 0.05, 0.01, 0.2)
    k.group = "Starboard lower pit"
    curb(
        k,
        [(800, 304), (640, 326), (572, 336), (548, 350), (574, 392), (602, 430), (640, 436), (800, 470)],
        [(800, 336), (640, 344), (580, 356), (574, 362), (592, 388), (607, 408), (640, 424), (800, 452)],
        13,
        (0.35, 1),
        0.16,
    )
    k.slab("Violet pit", low, [(590, 380), (680, 360), (840, 350), (840, 470), (640, 440)], 0.05)
    for path in (
        [(588, 362), (592, 370), (600, 366), (606, 354)],
        [(622, 352), (628, 361), (636, 359), (644, 348)],
    ):
        k.tube("Oil black", [facing(6.4).at(*p) for p in curve(path, 5)], 0.035, 10)
    k.slab(
        "Olive light",
        FLOOR,
        [(569, 353), (578, 349), (640, 337), (800, 322), (800, 336), (640, 349), (576, 364)],
        0.2,
        0.02,
        0.26,
    )


def leds(k, plane, a, b, tones, height=3.2, lift=0.02):
    for i, tone in enumerate(tones):
        p, q = blend(a, b, (i + 0.1) / len(tones)), blend(a, b, (i + 0.8) / len(tones))
        k.slab(tone, plane, [p, q, add(q, (0, height)), add(p, (0, height))], 0.01, 0.002, lift)


def seams(k, rng, plane, outline, rows, columns, tones, lift=0.02, fill=0.9, thick=0.03):
    """Salvaged plates riveted over a panel in an uneven grid."""
    cuts = [0]
    for j in range(rows):
        cuts.append(cuts[-1] + rng.uniform(0.7, 1.4))
    for j in range(rows):
        s = 0.0
        while s < 0.97:
            w = min(rng.uniform(0.6, 1.5) / columns, 1 - s)
            if rng.random() < fill:
                quad = patch(
                    outline,
                    s + 0.006,
                    cuts[j] / cuts[-1] + 0.01,
                    s + w - 0.006,
                    cuts[j + 1] / cuts[-1] - 0.01,
                )
                k.slab(rng.choice(tones), plane, quad, thick, 0.008, lift + rng.choice((0, 0.006, 0.014)))
            s += w


def podium(k):
    """The command table is built from scrap castings and hull plate."""
    rng = Random(23)
    bone = ("Rust bone", "Rust bone", "Rust plate")
    k.group = "Dish pedestal"
    x, y = AXIS
    k.lathe(
        "Rust bone",
        (x, y, 0),
        "z",
        [(1.2, 0.98), (1.56, 0.86), (1.62, 0.8), (1.86, 0.62), (1.88, 0.58), (1.86, 0.5)],
        96,
        0,
        False,
    )
    # The dish tips toward the pilot, so its hammered bowl fills with light.
    bowl = through((322, 266, 5.42), (322, 230, 6.7), (274, 247, 6.0))

    def oval(size):
        return [
            (322 + 48 * size * cos(tau * i / 64), 247.5 + 18 * size * sin(tau * i / 64)) for i in range(64)
        ]

    k.slab("Rust plate", bowl, oval(1.04), 0.1, 0.015, -0.02)
    k.frame("Rust bone", bowl, oval(1.05), oval(0.95), 0.05, 0.01, 0.03)
    k.slab("Dish gold", bowl, oval(0.96), 0.01, 0, -0.004)
    for size, low, tones in (
        (0.94, 0.78, ("Dish gold", "Dish shade", "Dish shade")),
        (0.77, 0.56, ("Dish glow", "Dish ember", "Dish glow")),
        (0.55, 0.3, ("Dish glow", "Dish glow", "Dish ember")),
        (0.29, 0.05, ("Dish ember", "Dish ember", "Dish glow")),
    ):
        # Hammered leaves overlap around the bowl.
        i = 0
        while i < 64:
            n = min(rng.randrange(3, 9), 64 - i)
            outer, inner = (oval(size) * 2)[i : i + n + 1], (oval(low) * 2)[i : i + n + 1]
            k.slab(rng.choice(tones), bowl, outer + inner[::-1], 0.004, 0, rng.uniform(0, 0.012))
            i += n
    for z, r in ((1.66, 0.83), (1.52, 0.93)):
        k.arc(
            "Oil black",
            AXIS,
            [(r - 0.08, z - 0.03), (r, z - 0.03), (r - 0.02, z + 0.01), (r - 0.08, z + 0.01)],
            0,
            tau,
            96,
        )
        k.arc(
            "Rust bone",
            AXIS,
            [(r - 0.06, z), (r + 0.03, z), (r - 0.01, z + 0.06), (r - 0.06, z + 0.06)],
            pi,
            tau * 0.97,
            60,
            0.01,
        )
    for i in range(20):
        a = pi + pi * (i + 0.5) / 20
        for r0, z0, r1, z1 in ((0.81, 1.64, 0.66, 1.84), (0.9, 1.3, 0.87, 1.48)):
            if rng.random() < 0.72:
                n = rng.uniform(0.05, 0.075)
                section = [(r0 + 0.012, z0), (r1 + 0.012, z1), (r1 - 0.03, z1), (r0 - 0.03, z0)]
                k.arc(rng.choice(bone), AXIS, section, a - n, a + n, 4, 0.005)
    # A flat buttress carries service blocks down the front of the pedestal.
    spine = through((302, 268, 5.32), (328, 268, 5.32), (300, 330, 5.0))
    k.slab("Rust bone", spine, [(316, 262), (330, 262), (328, 333), (286, 329), (300, 292)], 0.4, 0.02)
    seams(k, rng, spine, [(312, 268), (328, 268), (327, 330), (296, 327)], 7, 3, bone, 0.02, 0.8)
    for _ in range(16):
        u, v = rng.uniform(300, 322), rng.uniform(270, 322)
        w, h = rng.uniform(2, 5), rng.uniform(2, 5)
        k.slab(
            rng.choice(("Oil black", "Rust plate", "Duct", "Rust bone")),
            spine,
            [(u, v), (u + w, v), (u + w, v + h), (u, v + h)],
            0.04,
            0.006,
            rng.uniform(0.03, 0.06),
        )
    back = through((372, 262, 5.7), (404, 318, 5.3), (384, 262, 5.9))
    k.slab(
        "Rust dark", back, [(366, 256), (384, 256), (400, 290), (412, 300), (400, 322), (386, 318)], 0.2, 0.03
    )
    k.slab("Ember deep", back, [(383, 291), (385, 290.6), (386, 294.6), (384.2, 295)], 0.02, 0.004, 0.02)

    k.group = "Podium table"
    table = [
        (197, 304),
        (250, 298),
        (330, 296),
        (404, 300),
        (430, 298),
        (452, 306),
        (456, 318),
        (442, 332),
        (421, 338),
    ]
    table += [(366, 344), (246, 343), (222, 354), (206, 342), (186, 360), (183, 338)]
    k.slab("Rust plate", TOP, table, 0.16, 0.025)
    for quad, tone in (
        ([(200, 306), (240, 303), (246, 322), (214, 336), (190, 346), (188, 336)], "Rust brown"),
        ([(246, 324), (286, 329), (300, 345), (248, 346), (226, 352), (214, 340)], "Rust plate"),
        ([(290, 331), (328, 334), (350, 350), (304, 346)], "Rust brown"),
        ([(400, 310), (440, 304), (450, 312), (444, 326), (420, 334), (398, 324)], "Rust brown"),
    ):
        k.slab(tone, TOP, quad, 0.02, 0.008, 0.02)
    for u, v in ((406, 324), (418, 330), (430, 326)):
        k.slab(
            "Ochre worn", TOP, [(u, v), (u + 9, v - 1), (u + 10, v + 3), (u + 1, v + 4)], 0.006, 0.002, 0.03
        )

    k.group = "Podium drum"
    # Front plating follows a shallow arc and parts around a glowing slit.
    center = (-0.18, 6.55)

    def bow(half, r, z0, z1, tone, count=5, bevel=0.018, lean=0.0):
        for i in range(count):
            a0 = -pi / 2 - half + 2 * half * i / count + 0.004
            a1 = -pi / 2 - half + 2 * half * (i + 1) / count - 0.004
            section = [(r + lean, z0), (r, z1), (r - 0.3, z1), (r - 0.3, z0)]
            k.arc("Rust plate" if i % 2 else tone, center, section, a0, a1, 8, bevel)

    for args in (
        (0.41, 1.72, 0.8, 1.08, "Rust brown", 2, 0.014),
        (0.42, 1.735, 0.77, 0.8, "Oil black", 1, 0.0),
        (0.43, 1.77, 0.36, 0.45, "Rust bone", 1, 0.014),
        (0.44, 1.775, 0.33, 0.36, "Oil black", 1, 0.0),
        (0.45, 1.81, 0.03, 0.33, "Rust plate", 1, 0.018),
    ):
        bow(*args)
    k.arc(
        "Oil black",
        center,
        [(1.5, 0.0), (1.5, 1.0), (1.3, 1.0), (1.3, 0.0)],
        -pi / 2 - 0.42,
        -pi / 2 + 0.42,
        24,
    )
    k.arc(
        "Rust bone",
        center,
        [(1.75, 0.45), (1.75, 0.46), (1.3, 0.47), (1.3, 0.44)],
        -pi / 2 - 0.36,
        -pi / 2 + 0.36,
        24,
    )
    k.arc(
        "Holo disc",
        center,
        [(1.52, 0.68), (1.52, 0.74), (1.5, 0.74), (1.5, 0.68)],
        -pi / 2 - 0.24,
        -pi / 2 + 0.2,
        24,
    )
    for a in (-pi / 2 - 0.33, -pi / 2 + 0.31):
        c, s = cos(a), sin(a)
        k.beam(
            "Rust plate",
            (center[0] + 1.6 * c, center[1] + 1.6 * s, 0.5),
            (center[0] + 1.58 * c, center[1] + 1.58 * s, 0.8),
            0.13,
            0.16,
            0.012,
        )
    k.group = "Port strut"
    a, b, c = FLOOR.at(131, 414), FLOOR.at(176, 450), FLOOR.at(182, 447)
    front = span(a, b, TOP.at(214, 356))
    k.slab(
        "Rust plate",
        front,
        [(131, 414), (157, 372), (188, 384), (206, 356), (222, 355), (178, 450)],
        0.3,
        0.025,
    )
    k.slab("Rust bone", front, [(196, 372), (206, 356), (223, 355), (213, 380)], 0.05, 0.012, 0.03)
    k.slab("Rust bone", front, [(177, 412), (195, 375), (212, 382), (188, 426)], 0.05, 0.012, 0.03)
    k.slab("Rust brown", front, [(133, 414), (145, 397), (184, 425), (176, 447)], 0.05, 0.012, 0.03)
    k.slab("Rust plate", front, [(146, 395), (157, 377), (176, 395), (174, 410)], 0.05, 0.012, 0.03)
    flank = span(b, c, TOP.at(226, 354))
    k.slab("Oil black", flank, [(178, 450), (222, 356), (246, 346), (229, 424), (184, 446)], 0.04)
    k.ball("Raw steel", front.at(188, 390, 0.06), 0.05, 20)
    k.tube("Raw steel", [front.at(186, 389, 0.02), front.at(192, 392, 0.1)], 0.036, 14)
    blade = facing(4.95)
    k.slab(
        "Oil black",
        blade,
        [(160, 314), (166, 300), (177, 300), (180, 330), (182, 404), (178, 405), (160, 392)],
        0.2,
        0.02,
    )
    k.slab(
        "Olive light", blade, [(165, 302), (170, 298), (176, 299), (177.6, 312), (166, 312)], 0.1, 0.02, 0.04
    )
    k.slab(
        "Rust dark",
        blade,
        [(163, 362), (170, 334), (173, 312), (176, 314), (177, 397), (163, 390)],
        0.06,
        0.02,
        0.03,
    )
    k.slab(
        "Oil black",
        TOP,
        [(188, 357), (200, 343), (210, 341), (219, 343), (206, 348), (194, 362)],
        0.05,
        0.01,
        0.03,
    )


def locker(k):
    """The heavy starboard chest holds an open computer rack."""
    k.group = "Starboard chest"
    a, b, c = FLOOR.at(372, 434), FLOOR.at(419, 479), FLOOR.at(504, 445)
    left, right = upright(a, b), upright(b, c)
    near = right.at(410, 386)
    lid = span(near, right.at(482, 364), left.at(361, 353))
    k.slab(
        "Rust plate",
        lid,
        [(361, 353), (416, 341), (476, 362), (481, 366), (410, 387), (404, 384)],
        0.2,
        0.035,
    )
    k.slab("Rust plate", left, [(360, 354), (404, 384), (411, 388), (419, 479), (373, 435)], 0.3, 0.04)
    k.slab("Rust ochre", right, [(410, 386), (425, 382), (450, 446), (453, 468), (420, 479)], 0.3, 0.04)
    k.slab("Rust ochre", right, [(462, 371), (481, 365), (504, 445), (468, 460), (474, 438)], 0.3, 0.03)
    k.slab(
        "Rust ochre",
        right,
        [(446, 449), (474, 439), (504, 440), (504, 445), (420, 479), (422, 458)],
        0.3,
        0.02,
    )
    for plane, path in (
        (left, [(371, 414), (412, 453)]),
        (left, [(366, 381), (406, 412)]),
        (right, [(410, 454), (445, 443)]),
        (right, [(474, 433), (498, 425)]),
    ):
        p, q = path
        tone = "Oil black" if p[1] > 412 else "Rust bone"
        k.slab(tone, plane, [p, q, add(q, (0, 2.0)), add(p, (0, 2.0))], 0.02, 0, 0.012)
    k.slab("Rust bone", left, [(364, 358), (404, 385.6), (406, 410), (368, 380)], 0.03, 0.02, 0.02)
    k.group = "Computer rack"
    k.slab("Oil black", right, [(423, 379), (460, 369), (473, 439), (449, 447)], 0.05, 0, -0.12)
    k.slab("Duct", right, [(458, 368), (463, 369), (475, 438), (469, 440)], 0.12, 0.012, 0.02)
    k.slab("Slate worn", right, [(449, 446), (474, 438), (472, 442), (452, 449)], 0.1, 0.01, 0.02)
    rng = Random(9)
    rack = [(433, 379), (457, 371), (469, 436), (452, 442)]
    seams(k, rng, right, rack, 8, 2, ("Slate worn", "Olive dark", "Navy panel", "Oil black"), -0.05, 0.9)
    top = [(380, 350), (412, 342.4), (460, 368), (426, 378)]
    k.slab("Rust brown", lid, top, 0.03, 0.01, 0.02)
    for s in (0.36, 0.66):
        k.slab("Oil black", lid, patch(top, s, 0.02, s + 0.02, 0.98), 0.02, 0, 0.022)
    k.slab("Duct", lid, patch(top, 0.7, 0.03, 0.97, 0.97), 0.03, 0.01, 0.03)
    k.group = "Side stools"
    x, y, _ = point(428, 318, 5.75)
    k.lathe("Rust brown", (x, y, 0), "z", [(0.05, 0.36), (1.06, 0.42), (1.17, 0.4)], 40, 0, False)
    crate = facing(6.3)
    k.slab("Rust ochre", crate, [(440, 300), (456, 291), (480, 292), (480, 338), (450, 326)], 0.4, 0.02)
    k.slab(
        "Rust plate",
        through((440, 300, 6.2), (480, 291, 6.5), (460, 281, 7.2)),
        [(439, 299), (458, 281), (480, 290), (452, 306)],
        0.05,
        0.015,
    )
    k.slab(
        "Oil black",
        facing(5.6),
        [(452, 312), (466, 330), (478, 362), (470, 366), (440, 340), (436, 334)],
        0.1,
        0.02,
    )


def terminals(k):
    rng = Random(3)
    k.group = "Pilot terminal"
    face = through((203, 226, 5.62), (252, 226, 5.55), (204, 304, 5.4))
    k.slab(
        "Rust bone",
        face,
        [(203, 225), (252, 226), (247, 274), (241, 305), (203, 304), (201, 272)],
        0.4,
        0.022,
    )
    side = span(face.at(252, 226), face.at(241, 305), add(face.at(252, 226), (0.12, 0.6, 0)))
    k.slab(
        "Rust ochre",
        side,
        [(252, 225.6), (262, 232), (259, 268), (250, 299), (241, 305), (248, 274)],
        0.05,
        0.01,
    )
    cabinet(k, face.shifted(0.03), SCREENS["Pilot"], (0.09, 0.09), 0.08, "Rust bone", "Duct", 0.03)
    for v in (280.5, 292):
        k.slab(
            "Oil black",
            face,
            [(204, v), (241 - (v - 280) * 0.2, v), (240 - (v - 280) * 0.2, v + 6.6), (204, v + 6.6)],
            0.03,
            0.006,
            0.012,
        )
        tones = (
            "Glow lime",
            "Pip orange",
            "Pip orange",
            "Soot",
            "Pip",
            "Soot",
            "Pip",
            "Soot",
            "Pip",
            "Soot",
            "Glow lime",
        )
        leds(k, face, (207, v + 1.6), (238, v + 1.6), tones)
        k.slab(
            "Rust plate",
            face,
            [(203, v + 7.4), (240, v + 7.4), (240, v + 8.8), (203, v + 8.8)],
            0.05,
            0.008,
            0.03,
        )
    k.slab("Duct", facing(5.6), [(222, 212.6), (253, 212.6), (253, 219.4), (222, 219.4)], 0.14, 0.02)
    k.slab("Beacon rose", facing(5.52), [(232, 214), (251, 214), (251, 218), (232, 218)], 0.06, 0.015)
    k.box("Duct", point(243, 222, 5.6), (0.09, 0.09, 0.07), 0.01)
    k.group = "Chart terminal"
    face = through((391, 229, 5.6), (434, 229, 5.7), (398, 290, 5.45))
    shell = [(390, 228), (434, 229), (437, 292), (408, 298), (400, 288), (397, 274)]
    k.slab("Rust bone", face, shell, 0.35, 0.022)
    side = span(face.at(390, 228), face.at(397, 274), add(face.at(390, 228), (-0.12, 0.5, 0)))
    k.slab(
        "Rust ochre",
        side,
        [(390, 228.6), (380, 231), (383, 256), (393, 278), (400, 288), (397, 272)],
        0.05,
        0.01,
    )
    cabinet(k, face.shifted(0.03), SCREENS["Map"], (0.09, 0.09), 0.08, "Rust bone", "Duct", 0.03)
    k.slab("Oil black", face, [(404, 281), (435, 280), (435, 289), (407, 290.6)], 0.03, 0.006, 0.012)
    leds(
        k,
        face,
        (407, 283.6),
        (434, 282.4),
        ("Glow lime", "Soot", "Soot", "Pip orange", "Pip orange", "Soot", "Glow lime", "Glow lime"),
        4.0,
    )
    k.slab("Rust plate", face, [(398, 274.6), (436, 274), (436, 277), (400, 278)], 0.06, 0.01, 0.03)
    k.slab("Duct", facing(5.65), [(390, 217), (421, 216), (421, 222), (391, 222.6)], 0.14, 0.02)
    for i in range(7):
        k.slab(
            "Rust dark",
            facing(5.58),
            [(393 + 4 * i, 217.6), (395 + 4 * i, 217.6), (395 + 4 * i, 221.6), (393 + 4 * i, 221.6)],
            0.02,
        )
    k.box("Duct", point(412, 225, 5.68), (0.09, 0.09, 0.08), 0.01)

    k.group = "Relay monitor"
    face = through((247, 299, 5.1), (274, 305, 5.02), (242, 322, 4.98))
    k.slab("Rust bone", face, [(248, 296), (275, 304), (267, 332), (240, 322)], 0.12, 0.018)
    lid = span(face.at(248, 296), face.at(275, 304), point(270, 288, 5.5))
    k.slab("Rust plate", lid, [(248, 296), (262, 286), (290, 288), (294, 295), (275, 304)], 0.03, 0.01)
    side = span(face.at(275, 304), face.at(267, 332), point(292, 296, 5.4))
    k.slab("Oil black", side, [(275, 304), (294, 295), (286, 327), (267, 332)], 0.03, 0.008)
    k.slab("Glow bottle", face, RELAY, 0.02, 0, 0.022)
    k.frame("Rust bone", face, patch(RELAY, -0.1, -0.1, 1.1, 1.1), RELAY, 0.05, 0.01, 0.05)
    for i in range(1, 9):
        k.slab("Oil black", face, patch(RELAY, 0, i / 9, 1, i / 9 + 0.03), 0.002, 0, 0.026)

    k.group = "Contracts terminal"
    face = through((327, 278, 5.2), (369, 273, 5.2), (328, 332, 4.96))
    outer = [(326, 277), (370, 272), (399, 319), (327, 333)]
    glass = SCREENS["Contracts"]
    k.frame("Rust bone", face, outer, patch(glass, -0.03, -0.03, 1.03, 1.03), 0.16, 0.02, 0.06)
    k.slab("Rust dark", face, outer, 0.2, 0.02, -0.08)
    k.slab("Screen", face, glass, 0.02, 0, -0.02)
    k.frame("Charred", face, patch(glass, -0.06, -0.06, 1.06, 1.06), glass, 0.05, 0.004, 0.01)
    k.slab("Duct", face, [(371, 283), (374, 282), (392, 313), (389, 315)], 0.03, 0.01, 0.08)
    board = through((336, 333, 5.0), (396, 324, 5.1), (357, 351, 4.75))
    k.slab("Slate worn", board, [(335, 333), (396, 323.6), (422, 336), (357, 351)], 0.06, 0.012, 0.03)
    k.slab("Oil black", board, [(345, 334), (396, 326.4), (416, 335), (361, 347)], 0.02, 0, 0.034)
    keys = [(347, 335), (395, 327.6), (412, 335), (362, 345.4)]
    for j in range(5):
        for i in range(15):
            if rng.random() < 0.93:
                quad = patch(keys, (i + 0.1) / 15, (j + 0.12) / 5, (i + 0.86) / 15, (j + 0.8) / 5)
                k.slab(rng.choice(("Key bone", "Slate worn", "Olive light")), board, quad, 0.02, 0.003, 0.05)


def stars(k):
    rng = Random(90)
    k.group = "Deep space"
    far = facing(160)
    for _ in range(130):
        u, v = rng.uniform(-160, 800), rng.uniform(140, 190)
        r = rng.choice((0.13, 0.13, 0.17, 0.22))
        k.slab(
            rng.choice(("Star", "Star dim", "Star dim")),
            far,
            [(u - r, v), (u, v - r), (u + r, v), (u, v + r)],
            0.01,
        )


def headquarters():
    kit = Set()
    for part in (saucer, news, chart, hull, girders, decks, pits, podium, locker, terminals, stars):
        part(kit)
    return kit

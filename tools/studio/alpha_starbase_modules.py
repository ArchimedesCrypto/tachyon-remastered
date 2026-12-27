"""Repeated modules of Alpha Starbase, each built around its own origin in retail units.

art/alpha_starbase.json places them. Outer profiles follow the measured dimensions. The
panel work, machinery, glazing and lamps are original.
"""

from math import cos, pi, sin

import numpy as np

from tools.studio.alpha_starbase_core import approach_lamps, bay, core, crown
from tools.studio.alpha_starbase_kit import Shape, area, mirrored, ngon, quad4, shrink, turn, unit


def octagon(half, cut):
    """Octagon with flats at `half` and corners cut back to `cut`."""
    return [(half, -cut), (half, cut), (cut, half), (-cut, half), (-half, cut), (-half, -cut), (-cut, -half), (cut, -half)]


# Trusses and rails ---------------------------------------------------------------
def chord(s, length, over=True, single=True):
    """Half of the hexagonal boom: a long trapezoid lying over the open gap."""
    k = 1 if over else -1
    ring = [(-22.6, 9.3 * k), (22.6, 9.3 * k), (9.4, 22.6 * k), (-9.4, 22.6 * k)]
    a, b = -length - 0.2, length - 0.4
    if not s.fine:
        # In a pair the fourth side lies across a gap too narrow to see into.
        for i, name in ((1, "side"), (2, "top"), (3, "side"), (0, "under"))[: 4 if single else 3]:
            (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % 4]
            strip = [(x0, y0, b), (x0, y0, a), (x1, y1, a), (x1, y1, b)]
            s.strip(name, *(strip if k > 0 else [strip[n] for n in (1, 0, 3, 2)]))
        return
    s.loft("Works", [[(x, y, z) for x, y in ring] for z in (a, b)], bands=("under", "side", "top", "side"))
    ring = ring if over else ring[::-1]
    big = shrink(ring, -1.1)
    count = {98: 1, 196: 2, 392: 3}[length]
    for i in range(count):
        z = a + (b - a) * (i + 0.5) / count
        s.loft("Steel", [[(x, y, z + t) for x, y in r] for r, t in ((ring, -7), (big, 0), (ring, 7))], (False, False))
    y0, y1 = sorted((22 * k, 24.2 * k))
    s.bar("Works", (-5, y0, a + 12), (5, y1, b - 12), "-y" if k > 0 else "+y")


def truss(s, length):
    chord(s, length, True, False)
    chord(s, length, False, False)
    if not s.fine:
        return
    for z in (0,) if length == 98 else (-length / 3, length / 3):
        for k in (-1, 1):
            x0, x1 = sorted((k * 16.5, k * 22.4))
            s.bar("Steel", (x0, -9.6, z - 2.6), (x1, 9.6, z + 2.6), "-y+y")
            s.pipe("Steel", [(k * 19, -9.6, z - 21), (k * 19, 9.6, z)], 1.3, 3)
            s.pipe("Steel", [(k * 19, 9.6, z), (k * 19, -9.6, z + 21)], 1.3, 3)


def cap(s, both=False):
    """End plate of a boom with its running light. The module's +Z points into the boom."""
    with s.at(right=(-1, 0, 0)):
        for k in (1, -1)[: 2 if both else 1]:
            plate = [(-22.6, 9.4 * k), (22.6, 9.4 * k), (9.4, 22.6 * k), (-9.4, 22.6 * k)]
            if not s.fine:
                s.put("Works", [(x, y, 0.5) for x, y in plate[::k]])
                continue
            s.slab("Works", plate, 2.2, bevel=1.2)
            tip, base = (-1, 16 * k, 3.4), [(-4, 16 * k, 2.2), (2, 13 * k, 2.2), (2, 19 * k, 2.2)]
            for a, b in zip(base, base[1:] + base[:1]):
                s.put("Signal", (a, b, tip) if k > 0 else (b, a, tip))


ELBOW_90 = (((-12, 26), (33.3, 26)), ((-13, 20), (28, 1)), ((-21, 13), (-1, -28)), ((-26.7, 11), (-26.7, -33.1)))
ELBOW_45 = (((-14, 42.5), (31.2, 42.5)), ((-16, 27), (29, 19)), ((-31, -9), (7, -35)), ((-40.4, -20.6), (-8.4, -52.8)))


def elbow(s, rows):
    """Octagonal bend. Rows give the inner and outer edge of each section in plan."""
    rows = [(np.array(a, float), np.array(b, float)) for a, b in rows]

    def section(row, grow=0.0):
        inner, outer = row
        d = unit(outer - inner)
        inner, outer, half = inner - d * grow, outer + d * grow, 22.3 + grow
        ring = ((0, -9.3), (0, 9.3), (0.295, half), (0.705, half), (1, 9.3), (1, -9.3), (0.705, -half), (0.295, -half))
        return [(p[0], y, p[1]) for t, y in ring for p in [inner + (outer - inner) * t]]

    def between(t):
        i = min(int(t * 3), 2)
        f = t * 3 - i
        return tuple(p * (1 - f) + q * f for p, q in zip(rows[i], rows[i + 1]))

    if not s.fine:
        s.loft("Works", [[(x, 2.2 * y, z) for x, y, z in (r[i] for i in (0, 1, 4, 5))] for r in map(section, (rows[0], between(0.5), rows[-1]))], (False, False))
        return
    s.loft("Works", [section(r) for r in rows])
    for a, b in (rows[1:3],):
        corner = [r[0] + (r[1] - r[0]) * t for r, t in ((a, 0.35), (a, 0.65), (b, 0.65), (b, 0.35))]
        mid, right = np.mean(corner, 0), unit(corner[1] - corner[0])
        for y in (-1, 1):
            up = np.cross((0, y, 0), (right[0], 0, right[1]))
            with s.at((mid[0], 22.3 * y, mid[1]), (right[0], 0, right[1]), up):
                flat = [((p - mid) @ right, (p - mid) @ up[[0, 2]]) for p in corner]
                flat = flat if area(flat) > 0 else flat[::-1]
                s.slab("Hull", shrink(flat, 1.2), 1.4, bevel=1)
    for a, b in ((0.02, 0.15), (0.85, 0.98)):
        s.loft("Steel", [section(between(a)), section(between((a + b) / 2), 1.3), section(between(b))], (False, False))


# Junctions -------------------------------------------------------------------------
SIDE, CUT = 68.7, 28.4


def port(s, tri):
    """Triangular amber gallery behind armoured glass."""
    tri = [np.asarray(p, float) for p in tri]
    mid = np.mean(tri, 0)
    x = unit(tri[1] - tri[0])
    z = unit(np.cross(x, tri[2] - tri[0]))
    flat = [np.stack((x, np.cross(z, x))) @ (p - mid) for p in tri]
    with s.at(mid, x, tri[2] - tri[0]):
        if s.fine:
            s.put("Works", [(*p, 0) for p in flat])
            inner = s.rim("Steel", flat, 4, 3)
            s.glow("amber", inner, 0.4)
            s.put("Glass", [(*p, 2.2) for p in inner])
        else:
            s.glow("amber", flat)


def node(s):
    """Spherical junction: six hatches, twelve belts and eight lit corner ports."""
    axes = [np.array(v, float) for v in ((0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))]
    for n in axes:
        right = (1, 0, 0) if abs(n[1]) else np.cross((0, 1, 0), n)
        with s.at(n * SIDE, right, np.cross(n, right)):
            s.put("Works", [(*p, 0) for p in quad4(-CUT, -CUT, CUT, CUT)])
            s.slab("Hull", quad4(-23, -23, 23, 23), 2.6)
            s.spin([("Steel", 15, 2.6), ("Steel", 13, 6), ("Works", 9, 6), ("Works", 8, 4)], 12)
    for i, m in enumerate(axes):
        for n in axes[i + 1 :]:
            if m @ n:
                continue
            axis = np.cross(n, m)
            a, b = m * SIDE + n * CUT, n * SIDE + m * CUT
            s.quad("Works", (a - axis * CUT, a + axis * CUT, b + axis * CUT, b - axis * CUT))
            with s.at((a + b) / 2, axis, b - a):
                s.slab("Steel", quad4(-24, -11, 24, 11), 2.2)
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                tri = [(x * SIDE, y * CUT, z * CUT), (x * CUT, y * SIDE, z * CUT), (x * CUT, y * CUT, z * SIDE)]
                port(s, tri if x * y * z > 0 else tri[::-1])


def node_cap(s):
    """Low pedestal with the same lit corners."""
    top = 40.2
    s.put("Works", [(x, 0, z) for x, z in octagon(SIDE, CUT)])
    with s.at((0, top, 0), (1, 0, 0), (0, 0, -1)):
        s.put("Works", [(*p, 0) for p in quad4(-CUT, -CUT, CUT, CUT)])
        s.slab("Hull", quad4(-23, -23, 23, 23), 2)
    for q in range(4):
        with s.at((0, 0, 0), (cos(q * pi / 2), 0, -sin(q * pi / 2))):
            s.put("Works", [(-CUT, 0, SIDE), (CUT, 0, SIDE), (CUT, top, CUT), (-CUT, top, CUT)])
            with s.at((0, 0, SIDE), (1, 0, 0), (0, top, CUT - SIDE)):
                s.slab("Hull", quad4(-22, 5, 22, 24), 2.4)
                s.slab("Steel", quad4(-22, 29, 22, 50), 2.4)
            port(s, [(CUT, 0, SIDE), (SIDE, 0, CUT), (CUT, top, CUT)])


def coupler(s):
    """Armoured junction with a tunnel mouth and two round side sockets."""
    back, front, crest, top = -101.6, 112, 61, 94.6
    s.put("Works", [(-94.5, 0, back), (94.5, 0, back), (94.5, 0, front), (-94.5, 0, front)])
    s.put("Hull", [(-76, top, crest), (76, top, crest), (76, top, back), (-76, top, back)])
    s.put("Works", [(94.5, 0, back), (-94.5, 0, back), (-76, top, back), (76, top, back)])
    for k in (-1, 1):
        def side(poly):
            return poly if k > 0 else mirrored(poly)

        s.put("Hull", side([(94.5, 0, front), (94.5, 0, back), (76, top, back), (76, top, crest)]))
        with s.at((k * 94.5, 0, 0), (0, 0, -k), (-k * 18.5, top, 0)):
            # Here x runs aft on the right flank and forward on the left.
            s.slab("Works", side(quad4(-56, 74, 76, 90)), 3)
            s.slab("Hull", side(quad4(66, 6, 98, 66)), 3)
            s.slab("Hull", side([(-104, 6), (-62, 6), (-62, 62), (-82, 62)]), 3)
            s.clutter((-50, 76, 70, 88) if k > 0 else (-70, 76, 50, 88), 9, 400 + k, 6, 6, z=2)
        rows = []
        for x, mid, high, zs in (
            (84, 36, 51, (-59, -44, -7.5, 29, 44)),
            (110, 28, 39.5, (-49, -37, -7.5, 22, 34)),
            (136, 18, 26, (-33, -26, -7.5, 11, 18)),
        ):
            rows.append([(k * x, y, z) for y, z in zip((0, mid, high, mid, 0), zs)])
        s.loft("Hull", rows if s.fine else [[r[i] for i in (0, 2, 4)] for r in rows[::2]], (False, True))
        if s.fine:
            hoop = [[(x + k * d, y * g, (z + 7.5) * g - 7.5) for x, y, z in rows[1]] for d, g in ((-5, 1.03), (-3, 1.12), (3, 1.08), (5, 0.96))]
            s.loft("Steel", hoop, (False, False))
            with s.at((k * 136, 0, -7.5), (0, 0, -k), (0, 1, 0)):
                s.slab("Works", quad4(-15, 2, 15, 15), 1.2, bevel=0.6)
                s.glow("amber", quad4(-9, 6, 9, 10), 1.4)
    arch = [(-38, 0, 112), (-44, 38, 91.5), (-29, 57, 81), (0, 68, 75), (29, 57, 81), (44, 38, 91.5), (38, 0, 112)]
    s.put("Works", [(-94.5, 0, front), *arch[:4], (0, top, crest), (-76, top, crest)])
    s.put("Works", [*arch[3:], (94.5, 0, front), (76, top, crest), (0, top, crest)])
    with s.at((0, 0, front), (1, 0, 0), (0, top, crest - front)):
        for k in (-1, 1):
            s.slab("Hull", [(k * 52, 4), (k * 92, 4), (k * 82, 62), (k * 62, 62), (k * 52, 48)], 4)
        s.slab("Steel", quad4(-24, 84, 24, 102), 4)
    # Hood, lip and the short dark bore behind it.
    outer = [(-38, 0, 112), (-34, 43, 102), (-17, 57, 102), (0, 62, 102), (17, 57, 102), (34, 43, 102), (38, 0, 112)]
    lip = [(-37, 0, 113), (-27, 31, 111), (-14, 43, 114), (0, 47, 118), (14, 43, 114), (27, 31, 111), (37, 0, 113)]
    deep = [(x * 0.96, y * 0.96, 60) for x, y, _ in lip]
    if not s.fine:
        s.put("Ink", arch[::-1])
        return
    for a, b, name in ((arch, outer, "Hull"), (outer, lip, "Steel"), (lip, deep, "Works")):
        for i in range(6):
            s.quad(name, (a[i], b[i], b[i + 1], a[i + 1]))
    s.put("Ink", deep[::-1])
    with s.at((0, top, 0), (1, 0, 0), (0, 0, -1)):
        s.slab("Works", [(-52, -20), (-30, -46), (30, -46), (52, -20), (52, 6), (-52, 6)], 3)
        s.slab("Hull", quad4(-60, 18, 60, 44), 4)
        s.slab("Hull", quad4(-60, 54, 60, 92), 4)
        s.clutter((-44, -36, 44, 4), 14, 420, 6, 8, keep=lambda x, y: abs(x) - y < 70, z=2)
        s.clutter((-54, 58, 54, 90), 12, 421, 6, 9, z=3)
    with s.at((0, 0, back), (-1, 0, 0), (0, 1, 0)):
        for k in (-1, 1):
            s.slab("Hull", [(k * 88, 4), (k * 52, 4), (k * 40, 88), (k * 74, 88)], 3)
        s.windows((-34, 48, 34, 84), 8, 4, 0.6, 430)
        s.clutter((-40, 4, 40, 42), 14, 431, 6, 8)


def umbilical_end(s):
    """Transition from the square umbilical to the boom, with louvred notches."""
    sides = [(-75, -40), (-25, -40), (-25, -13), (21, -13), (53, -40), (95.2, -40), (95.2, 40), (53, 40), (21, 13), (-25, 13), (-25, 40), (-75, 40)]
    crest = [(-75, -40), (-50, -63.3), (53, -63.3), (53, 63.3), (-50, 63.3), (-75, 40)]
    if not s.fine:
        s.loft("Hull", [[(x, y, z) for x, y in quad4(-40, -40, 40, 40)] for z in (-75, 95.2)], (False, False))
        s.loft("Hull", [[(x, y, z) for z, y in crest] for x in (-13.3, 13.3)])
        s.loft("Hull", [[(x * g, y * g, z) for x, y in quad4(-40, -40, 40, 40)] for z, g in ((-75, 1), (-106.9, 0.5))], (False, False))
        return
    s.loft("Hull", [[(x, y, z) for z, y in sides] for x in (-40, 40)])
    s.loft("Hull", [[(x, y, z) for z, y in crest] for x in (-13.3, 13.3)])
    square = [(40, -40), (40, 40), (40, 40), (-40, 40), (-40, 40), (-40, -40), (-40, -40), (40, -40)]
    s.loft("Hull", [[(x, y, -75) for x, y in square], [(x, y, -106.9) for x, y in octagon(23, 9.5)]], (False, True))
    for k in (-1, 1):
        for x in (-26.6, 26.6):
            for i in range(3):
                y0, y1 = sorted((k * 13, k * 17))
                s.bar("Steel", (x - 11, y0, i * 13 - 20), (x + 11, y1, i * 13 - 14), "-y" if k > 0 else "+y")
            with s.at((x, k * 40, 0), (k, 0, 0), (0, 0, -1)):
                for y0, y1 in ((-84, -60), (34, 62)):
                    s.slab("Works", quad4(-10, y0, 10, y1), 1.6)
        with s.at((0, k * 63.3, 0), (k, 0, 0), (0, 0, -1)):
            s.slab("Works", quad4(-9, -44, 9, 42), 1.6)
        with s.at((k * 40, 0, 0), (0, 0, -k), (0, 1, 0)):
            def side(poly):
                return poly if k > 0 else mirrored(poly)

            s.strip("ribs", *((x, y, 0.6) for x, y in side(quad4(-84, -7, 20, 7))))
            s.slab("Steel", side([(-20, -9), (46, -2), (46, 2), (-20, 9)]), 2.4)
        with s.at((k * 13.3, 0, 0), (0, 0, -k), (0, 1, 0)):
            for y in (-52, 52):
                s.slab("Works", quad4(-40, y - 7, 36, y + 7), 1.4)
    rows = ((1, 84), (1.05, 86), (1.05, 93), (1, 95))
    s.loft("Steel", [[(x * g, y * g, z) for x, y in quad4(-40, -40, 40, 40)] for g, z in rows], (False, False))


def umbilical(s):
    """Square personnel and cargo trunk with rails above and below."""
    ring = quad4(-40, -40, 40, 40)
    s.loft("Works", [[(x, y, z) for x, y in ring] for z in (-200, 200)], (False, False), ("duct", "flank", "duct", "flank"))
    if not s.fine:
        return
    for a in (-200, 180):
        rows = ((1, 0.5), (1.045, 10), (1, 19.5))
        s.loft("Steel", [[(x * g, y * g, a + z) for x, y in ring] for g, z in rows], (False, False))
    for k in (-1, 1):
        with s.at((0, k * 40, 0), (0, 0, 1), (k, 0, 0)):
            for x in (-122, 0, 122):
                s.slab("Hull", [(x - 24, -26), (x + 24, -26), (x + 14, 26), (x - 14, 26)] if x else quad4(-18, -28, 18, 28), 3.4, "Steel")
            s.pipe("Works", [(-150, 0, 1), (150, 0, 1)], 4, 5)
        with s.at((k * 40, 0, 0), (0, 0, -k), (0, 1, 0)):
            s.pipe("Steel", [(-178, 0, 1), (178, 0, 1)], 3.2, 5)
            for x in (-104, 104):
                s.slab("Hull", [(x - 44, 12), (x + 44, 12), (x + 32, 32), (x - 32, 32)], 2.6)
            s.windows((-50, 14, 50, 32), 10, 2, 0.55, 450 + k)
            s.windows((-50, -32, 50, -14), 10, 2, 0.55, 452 + k)


# Reactors --------------------------------------------------------------------------
def reactor(s):
    """Half of a reactor: machinery hall, twin arch fins, bright field coil and injector."""
    hall = quad4(-136, -125, 136, 125)
    s.loft("Hull", [[(x, y, z) for x, z in hall] for y in (-149.7, 0)], (False, False))
    s.loft("Hull", [[(x, 0, z) for x, z in hall], [(x, 134, z) for x, z in quad4(-136, -78, 136, 78)]], (False, True))
    fin = [(-175.4, 0), (175.4, 0), (75, 239), (42, 261.9), (-42, 261.9), (-75, 239)]
    arc = [(123, 0), (74, 151), (50, 212), (29, 232)] if s.fine else [(123, 0), (42, 226)]
    arc += [(-z, y) for z, y in arc[::-1]]
    for k in (-1, 1):
        s.loft("Hull", [[(k * x, y, z) for z, y in fin] for x in (36, 75)])
        # Shoulder housings on the flanks.
        rows = ((75, 68, 48, 182, 202), (136, 32, 23, 156, 166))
        s.loft("Works", [[(k * x, y, z) for z, y in ((-a, 134), (a, 134), (b, h), (0, t), (-b, h))] for x, a, b, h, t in rows], (False, True))
        with s.at((k * 136, 0, 0), (0, 0, -k), (0, 1, 0)):
            s.slab("Works", [(-52, -132), (68, -132), (68, -40), (30, 40), (-14, 66), (-14, 6), (-52, -30)], 2)
            s.clutter((-46, -126, 62, -46), 30, 500 + k, 3, 9, z=2)
            if s.fine:
                s.slab("Hull", quad4(-118, -140, -62, -60), 2)
                s.slab("Hull", quad4(76, -140, 118, -20), 2)
                s.slab("Hull", [(-90, 10), (-26, 10), (-26, 86), (-76, 86)], 2)
            s.spin([("Steel", 13, 0), ("Steel", 12, 3), ("Works", 9, 3), ("Works", 9, 1)], 12, 14, 88)
        for q in (-1, 1):
            # Shuttle cradles standing on both faces of the hall.
            with s.at((k * 105.5, -75, q * 125), (q, 0, 0)):
                s.slab("Works", [(-24, -66), (24, -66), (24, 40), (12, 68), (-12, 68), (-24, 40)], 2)
                if s.fine:
                    s.slab("Hull", [(-15, -40), (15, -40), (15, 20), (6, 52), (-6, 52), (-15, 20)], 5, "Steel", z=2, bevel=2)
                    s.windows((-13, -30, 13, -10), 4, 2, 0.8, 510 + k, z=7.4)
                s.block("Steel", 0, -54, 34, 10, 4, 2, 1)
            with s.at((k * 105.5, 0, q * 125), (q, 0, 0), (0, 134, -q * 47)):
                s.slab("Works", quad4(-22, 14, 22, 116), 2)
                s.clutter((-18, 20, 18, 110), 12, 520 + k, 5, 9, z=2)
            up = np.array((0, 239, -q * 100.4))
            with s.at((k * 55.5, 0, q * 175.4), (q, 0, 0), up):
                for y0, y1 in ((8, 120), (132, 245)) if s.fine else ():
                    s.slab("Hull", quad4(-14, y0, 14, y1), 2.2, "Steel")
    for (z0, y0), (z1, y1) in zip(arc, arc[1:]):
        s.quad("Steel", ((-36, y0, z0), (36, y0, z0), (36, y1, z1), (-36, y1, z1)))
    if s.fine:
        for x, r, name, sides in ((-24, 5.5, "Steel", 6), (0, 4, "Steel", 6), (24, 5.5, "Steel", 6), (-12, 2, "Drive", 4), (12, 2, "Drive", 4)):
            s.pipe(name, [(x, y, z) for z, y in arc], r, sides)
    # Ladders up both faces of the hall.
    for q in (-1, 1):
        with s.at((0, -75, q * 125), (q, 0, 0)):
            s.slab("Works", quad4(-70, -72, 70, 72), 1.5)
            for y in (-54, -4, 46):
                s.slab("Hull", quad4(-37, y - 10, 37, y + 10), 4, "Steel", 1.5)
            for y in (-29, 21):
                for x in (-8, 8):
                    s.block("Steel", x, y, 3, 26, 3, 1.5, 0.5)
            for k in (-1, 1):
                s.clutter((k * 53 - 13, -66, k * 53 + 13, 66), 14, 530 + k, 5, 8, z=1.5)
    s.loft("Hull", [[(-32, 0, 105), (32, 0, 105), (32, 103, 86), (-32, 103, 86)], [(-19.5, 0, 235.5), (19.5, 0, 235.5), (13, 28, 220), (-13, 28, 220)]], (False, True))
    if s.fine:
        with s.at((0, 28, 220), (1, 0, 0), (0, 75, -134)):
            s.slab("Works", [(-10, 4), (10, 4), (22, 78), (-22, 78)], 3)
            s.slab("Works", quad4(-22, 92, 22, 146), 3)
            for i in range(4):
                s.block("Steel", 0, 20 + i * 14, 20 + i * 3, 4, 3, 3, 0.8)


def reactor_core(s):
    """Belt joining two reactor halves, with the injection boss in front."""
    belt = [(-79, -78.5), (79, -78.5), (79, -46), (125.7, -19), (125.7, 17.5), (79, 45), (79, 103), (-79, 103), (-79, 45), (-125.7, 17.5), (-125.7, -19), (-79, -46)]
    s.loft("Hull", [[(x, y, z) for x, z in belt] for y in (-30, 30)])
    if s.fine:
        s.loft("Works", [[(x * g, y, z * g) for x, z in belt] for y, g in ((-9, 1), (-8, 1.015), (8, 1.015), (9, 1))], (False, False))
    face = [(79, -30), (79, 30), (29.5, 53), (17, 66), (-17, 66), (-29.5, 53), (-79, 30), (-79, -30), (-29.5, -53), (-17, -66), (17, -66), (29.5, -53)]
    s.loft("Hull", [[(x, y, z) for x, y in face] for z in (99, 103.4)], (False, True))

    def boss(a, b, c, d, z):
        return [(a, -b, z), (a, b, z), (c, d, z), (-c, d, z), (-a, b, z), (-a, -b, z), (-c, -d, z), (c, -d, z)]

    knob = [boss(29.5, 53, 17, 66, 103), boss(22, 53, 11, 66, 133), boss(11, 46, 7, 51, 139.4)]
    s.loft("Works", knob if s.fine else knob[::2], (False, True))
    with s.at((0, 0, 139.4)):
        s.slab("Steel", quad4(-8, -42, 8, 42), 1)
        for i in range(5) if s.fine else ():
            s.glow("strip", quad4(-5, i * 15 - 34, 5, i * 15 - 26), 1.4, "Drive")
    for k in (-1, 1):
        with s.at((k * 53, 0, 103.4)):
            s.block("Works", 0, 0, 28, 44, 2.5, 0, 1.5)
            s.clutter((-12, -20, 12, 20), 8, 540, 4, 6, z=2.5)


def plasma(s):
    """Charged coupling between neighbouring reactors: an arc tube in a steel cage."""
    ring = ngon(9.1, 8 if s.fine else 4, 0)
    if not s.fine:
        s.loft("Drive", [[(x, y, z) for y, z in ring] for x in (-31, 30)], (False, False))
        s.put("Glass", [(-29, 7, 7), (28, 7, 7), (28, 9.1, 0), (-29, 9.1, 0)])
        return
    s.pipe("Drive", [(-31, 0, 0), (30, 0, 0)], 5.5, 8)
    s.loft("Glass", [[(x, y * 0.86, z * 0.86) for y, z in ring] for x in (-29, 28)], (False, False))
    for y, z in ngon(8, 4, 0):
        s.pipe("Steel", [(-31, y, z), (30, y, z)], 1.1, 4)
    for x in (-31, -2, 26):
        s.loft("Steel", [[(x + d, y, z) for y, z in ring] for d in (0, 4)], (False, False))


# Habitats --------------------------------------------------------------------------
def habitat(s):
    """Stacked hangar block with window walls, corner pylons and a berthing eye."""
    low, notch, high = -133.5, -94, 137.6
    s.loft("Hull", [[(x, y, z) for x, z in ((-283, 111), (-191, -111), (191, -111), (283, 111))] for y in (notch, high)], (False, True))
    s.put("Hull", [(x, notch, z) for x, z in ((-170, 111), (-170, -111), (170, -111), (170, 111))])
    for k in (-1, 1):
        foot = [(k * 170, 111), (k * 170, -111), (k * 191, -111), (k * 283, 111)]
        s.loft("Hull", [[(x, y, z) for x, z in foot] for y in (low, notch)], (True, False))
    with s.at((0, 0, 111)):
        window_wall(s, 62, 164, 17, 600)
        for k in (-1, 1):
            pylon(s, k, low, high)
        s.slab("Works", [(-34, -76), (24, -76), (58, 104), (-58, 104)], 4, "Steel")
        s.spin([("Steel", 27, 4), ("Steel", 27, 9), ("Works", 21, 9), ("Ink", 19, 5)], 20, 0, 46)
        s.clutter((-26, -70, 22, 14), 24, 620, 6, 8, z=4)
        s.clutter((-46, 78, 46, 100), 12, 621, 6, 8, z=4)
    with s.at((0, 0, -111), (-1, 0, 0)):
        if s.fine:
            window_wall(s, 68, 182, 19, 640)
        cross = [(22, -80), (30, -42), (62, -34), (62, 34), (34, 48), (22, 92)]
        s.slab("Works", cross + [(-x, y) for x, y in cross[::-1]], 4, "Steel")
        s.spin([("Steel", 27, 4), ("Steel", 27, 9), ("Works", 21, 9), ("Ink", 19, 5)], 20, 0, 4)
        for i, box in enumerate(((-58, -30, -30, 28), (30, -30, 58, 28), (-18, -74, 18, -28), (-18, 38, 18, 88))):
            s.clutter(box, 12, 650 + i, 6, 8, z=4)
    for k in (-1, 1):
        with s.at((k * 237, 0, 0), (-92, 0, -222 * k)):
            flank(s, low, high)
    with s.at((0, high, 0), (1, 0, 0), (0, 0, -1)):
        s.slab("Works", [(-170, -26), (170, -26), (196, 4), (168, 74), (74, 98), (-74, 98), (-168, 74), (-196, 4)], 3, "Steel")
        for k in (-1, 1):
            s.slab("Hull", [(k * 250, -100), (k * 40, -100), (k * 40, -40), (k * 214, -40)], 3)
            s.spin([("Hull", 23, 3), ("Hull", 22, 8), ("Ink", 16, 8), ("Ink", 15, 5)], 14, k * 164, 24)
            s.block("Steel", k * 12, -66, 10, 60, 6, 0, 2)
            s.clutter(quad_box(k, 24, 136, -18, 66), 34, 660 + k, 7, 11, z=3)
    with s.at((0, notch, 0), (1, 0, 0), (0, 0, 1)):
        s.spin([("Steel", 40, 0), ("Steel", 38, 6), ("Works", 26, 6), ("Works", 24, 3)], 16)
        for k in (-1, 1):
            s.block("Works", k * 104, 0, 90, 150, 3, 0, 1.5)
            s.clutter((k * 104 - 40, -70, k * 104 + 40, 70), 14, 670 + k, 6, 11, z=3)


def quad_box(k, low, high, y0, y1):
    return (low, y0, high, y1) if k > 0 else (-high, y0, -low, y1)


def window_wall(s, x0, x1, cols, seed):
    for k in (-1, 1):
        for r in range(0, 6, 1 if s.fine else 3):
            y = r * 35 - 74
            s.windows(quad_box(k, x0, x1, y - 5, y + 5), cols, 1, 0.55, seed + r * 2 + k, 0.9, 0.6)


def pylon(s, k, low, high):
    """Corner tower with a cable bay over a ladder of heat exchangers."""
    s.slab("Hull", quad4(k * 226 - 55, low + 2, k * 226 + 55, high - 2), 4)
    s.rim("Steel", [(k * 206, 40), (k * 246, 40), (k * 252, 128), (k * 200, 128)], 4, 4, "Works", 4)
    s.rim("Steel", [(k * 200, -122), (k * 252, -122), (k * 246, 30), (k * 206, 30)], 4, 4, "Works", 4)
    for i in range(5):
        s.block("Steel", k * 226, i * 15 - 108, 34, 7, 3, 4, 0.8)
    if s.fine:
        for x in (216, 236):
            s.pipe("Steel", [(k * x, -30, 7), (k * x, 20, 7)], 4)
        s.pipe("Steel", [(k * 214, 48, 7), (k * 238, 72, 7), (k * 214, 96, 7), (k * 238, 122, 7)], 4)
        for x in (188, 264):
            s.pipe("Steel", [(k * x, -104, 5), (k * x, 84, 5)], 3, 3)


def flank(s, low, high):
    """Slanted end: two service columns either side of a dark spine."""
    s.slab("Works", quad4(-13, low + 2, 13, high - 2), 2, "Steel")
    s.clutter((-10, low + 6, 10, high - 6), 22, 630, 5, 6.5, z=2)
    for x in (-55, 55):
        s.slab("Steel", quad4(x - 7, -78, x + 7, 64), 4)
        with s.at((x, 98, 0)):
            s.slab("Works", ngon(34, 8), 4, "Steel")
            s.spin([("Steel", 21, 4), ("Steel", 20, 9), ("Works", 13, 9), ("Works", 12, 6)], 16)
        with s.at((x, -100, 0)):
            s.slab("Works", quad4(-24, -22, 24, 22), 3, "Steel")
            s.spin([("Steel", 16, 3), ("Steel", 14, 8), ("Works", 9, 8), ("Works", 8, 5)], 12)


# Landing pads ----------------------------------------------------------------------
DECK = 352


def pad(s):
    """Landing deck with eight claws. The painted octagon spans the deck once."""
    top = [(175, 32, -72), (175, 32, 72), (72, 32, 175), (-72, 32, 175), (-175, 32, 72), (-175, 32, -72), (-72, 32, -175), (72, 32, -175)][::-1]
    s.put("Pad", top, [(0.5 + x / DECK, 0.5 - z / DECK) for x, _, z in top])
    outline = []
    for q in range(4):
        with s.at((0, 0, 0), (round(cos(q * pi / 2)), 0, round(sin(q * pi / 2)))):
            pad_side(s)
        c, d = round(cos(q * pi / 2)), round(sin(q * pi / 2))
        corner = ((175, -72), (175, 72), (210.3, 138), (192, 156), (162, 146), (146, 162), (156, 192), (138, 210.3))
        corner = corner if s.fine else [corner[i] for i in (0, 1, 2, 7)]
        outline += [(c * x - d * z, 0, d * x + c * z) for x, z in corner]
    s.put("Works", outline)
    with s.at((0, 32, 0), (1, 0, 0), (0, 0, -1)):
        # Touchdown brackets, lit from below the deck.
        bracket = [(-22, 32), (22, 32), (22, 50), (16, 50), (16, 38), (-16, 38), (-16, 50), (-22, 50)]
        stop = [(30, -16), (36, -16), (36, -3), (46, -3), (46, 3), (36, 3), (36, 16), (30, 16)]
        for k in (-1, 1):
            if s.fine:
                s.glow("green", [(x * k, -y * k) for x, y in bracket], 0.5)
                s.glow("green", [(x * k, y * k) for x, y in stop], 0.5)
                for j in (-1, 1):
                    s.pipe("Steel", [(k * 82, j * 88, 1.5), (k * 113, j * 88, 1.5), (k * 113, j * 62, 1.5)], 3, 4)
                s.slab("Steel", quad4(k * 132 - 6, -34, k * 132 + 6, 34), 1.5)
            else:
                s.glow("green", quad4(-22, k * 41 - 9, 22, k * 41 + 9), 1)
    if s.fine:
        with s.at((0, 0, 0), (1, 0, 0), (0, 0, 1)):
            for y in (-36, 36):
                s.block("Steel", 0, y, 150, 12, 5, 0, 1.5)
            for k in (-1, 1):
                s.block("Hull", k * 112, 0, 40, 130, 5, 0, 1.5)
                s.clutter((-90, k * 110 - 26, 90, k * 110 + 26), 14, 710 + k, 7, 12)


def pad_side(s):
    s.put("Works", [(175, 0, 72), (175, 0, -72), (175, 32, -72), (175, 32, 72)])
    for flip in (False, True):
        def face(finish, *points):
            s.put(finish, [(z, y, x) for x, y, z in points][::-1] if flip else points)

        face("Hull", (175, 32, 72), (192, 0, 156), (210.3, 0, 138))
        face("Works", (175, 32, 72), (162, 0, 146), (192, 0, 156))
        face("Works", (175, 0, 72), (175, 32, 72), (210.3, 0, 138))
        face("Works", (175, 32, 72), (136, 32, 111), (162, 0, 146))
        if s.fine:
            face("Hull", (136, 32, 111), (153, 22, 146), (162, 0, 146))
    if not s.fine:
        s.put("Hull", [(136, 32, 111), (111, 32, 136), (146, 0, 162), (162, 0, 146)])
        return
    s.put("Hull", [(136, 32, 111), (111, 32, 136), (146, 22, 153), (153, 22, 146)])
    s.put("Hull", [(153, 22, 146), (146, 22, 153), (146, 0, 162), (162, 0, 146)])
    with s.at((0, 16, 175)):
        s.slab("Hull", [(-20, -13), (20, -13), (11, 11), (-11, 11)], 2.5)
        for k in (-1, 1):
            s.clutter((k * 45 - 21, -13, k * 45 + 21, 13), 6, 700 + k, 3, 7)
    if s.fine:
        with s.at((0, 32, 0), (1, 0, 0), (0, 0, -1)):
            for k in (-1, 1):
                s.block("Steel", k * 60, -166, 12, 6, 4, 0, 1)
                s.glow("green", quad4(k * 60 - 4, -167.5, k * 60 + 4, -164.5), 4.3)
            s.loft("Steel", [[(x, y, z) for y, z in ((-174.8, 0), (-172, 2.6), (-169, 0))] for x in (-52, 52)])


# Antennas and lamps ----------------------------------------------------------------
def mast(s):
    """Antenna mast: pedestal, dish petals, long ribs, yard arm and tapered blade."""
    def pedestal(a, b, c, d, y):
        return [(a, y, -b), (a, y, b), (c, y, d), (-c, y, d), (-a, y, b), (-a, y, -b), (-c, y, -d), (c, y, -d)]

    def section(x, y, z):
        return [(x, y, -z), (x, y, z), (-x, y, z), (-x, y, -z)]

    s.loft("Hull", [pedestal(24.5, 10, 10.5, 25, 0), pedestal(23.5, 12, 18.5, 16, 74)], (False, True))
    spar = [section(15, 74, 6), section(12.5, 132, 5), section(9.5, 192, 4), section(6.5, 244, 3), section(3.5, 272, 2), section(0.3, 394.8, 0.3)]
    s.loft("Works", spar if s.fine else [spar[0], spar[3], spar[5]], (False, False))
    blade = ((2, 299), (25, 299), (17, 340), (0.3, 394))
    s.loft("Works", [[(x, y, z) for x, y in blade] for z in (-0.7, 0.7)])
    for k in (-1, 1):
        petal(s, k)
        if not s.fine:
            # The long rib and the yard arm as flat blades.
            for blade in ([(0, 81, k * 6), (0, 74, k * 16), (0, 129, k * 145), (0, 131, k * 143)], [(k * 6, 244, 0), (k * 104, 264, 0), (k * 104, 272, 0), (k * 3, 272, 0)]):
                s.put("Hull", blade)
                s.put("Hull", blade[::-1])
            continue
        s.loft("Hull", [[(-15, 81, k * 6), (15, 81, k * 6), (18.5, 74, k * 16), (-18.5, 74, k * 16)], [(-9, 131, k * 143), (9, 131, k * 143), (9, 129, k * 145.4), (-9, 129, k * 145.4)]], (False, s.fine))
        if s.fine:
            with s.at((0, 81, k * 6), (-k, 0, 0), (0, 50, k * 137)):
                for i in range(3):
                    w = 21 - i * 4
                    s.rim("Steel", quad4(-w / 2, 12 + i * 42, w / 2, 48 + i * 42), 2, 2, "Works")
        # Yard arm and its needle receivers.
        s.loft("Hull", [[(k * 3, 272, -2), (k * 3, 272, 2), (k * 6, 244, 3), (k * 6, 244, -3)], [(k * 104, 272, -0.8), (k * 104, 272, 0.8), (k * 104, 264, 0.8), (k * 104, 264, -0.8)]], (False, False))
        needle = ((227, 0.3), (259, 4), (302, 4), (316, 0.3)) if k > 0 else ((240, 0.3), (263, 4), (293, 4), (303, 0.3))
        s.loft("Steel", [[(k * 107.5 + r * u, y, r * v * 0.6) for u, v in ngon(1, 4, 0)] for y, r in (needle if s.fine else needle[1:3])], (False, False))
    if not s.fine:
        return
    for root, tip in (
        ([(-9, 200, -4), (-9, 200, 4), (-9, 184, 4), (-9, 184, -4)], [(-39, 200, -0.5), (-39, 200, 0.5), (-39, 189, 0.5), (-39, 189, -0.5)]),
        ([(9, 200, -4), (9, 200, 4), (9, 184, 4), (9, 184, -4)], [(65, 213, -0.5), (65, 213, 0.5), (65, 206, 0.5), (65, 206, -0.5)]),
        ([(-8, 200, 4), (8, 200, 4), (6.5, 244, 3), (-6.5, 244, 3)], [(-0.6, 241, 89), (0.6, 241, 89), (0.6, 259, 89), (-0.6, 259, 89)]),
        ([(-11, 132, -5), (11, 132, -5), (9, 184, -4), (-9, 184, -4)], [(-0.6, 140, -34), (0.6, 140, -34), (3, 182, -67), (-3, 182, -67)]),
    ):
        s.loft("Hull", [root, tip], (False, s.fine))
    if s.fine:
        s.loft("Steel", [[(44.5 + r * u, y, 4 + r * v) for u, v in ngon(1, 4, 0)] for y, r in ((168, 0.3), (187, 2.8), (213, 2.8), (221, 0.3))])
        for x, y in ((-39.5, 287), (39.5, 278)):
            s.pipe("Steel", [(x, 270, 0), (x, y, 0)], 1.4, 4)
        s.loft("Works", [[(x - 39, y + 293, z) for x, y in octagon(r, r * 0.42)] for r, z in ((10, -2), (8, 2.5))])
        s.bar("Works", (26, 277, -0.6), (53, 283, 2.2))
        s.pipe("Signal", [(0, 386, 0), (0, 394, 0)], 1.6, 4)


def petal(s, k):
    """One reflector wing on its stay."""
    p = [(72, 108, 11), (28, 120.5, 111), (25, 132, 140.5), (129, 135, 65), (116, 135, 32.5), (116, 135, -32.5), (129, 135, -65), (25, 132, -140.5), (28, 120.5, -111), (72, 108, -11)]
    p = [np.array((k * x, y, z), float) for x, y, z in p]
    drop = np.array((0, 3.2 if s.fine else 0, 0))
    stay = [(k * 15, 81, -6), (k * 15, 81, 6), (k * 23.5, 74, 12), (k * 23.5, 74, -12)]
    if s.fine:
        s.loft("Hull", [stay, [(k * 72, 108, -11), (k * 72, 108, 11), (k * 77, 104, 12), (k * 77, 104, -12)]], (False, False))
    for ids in ((0, 1, 2, 3), (0, 3, 4), (9, 0, 4, 5), (9, 5, 6), (9, 6, 7, 8)):
        face = [p[i] for i in ids] if k > 0 else [p[i] for i in ids[::-1]]
        s.quad("Steel", face)
        s.quad("Hull", [q - drop for q in face][::-1])
        if s.fine and len(ids) == 4:
            a, b, c, d = (p[i] + (0, 1, 0) for i in ids)
            for t in (0.25, 0.5, 0.75):
                s.pipe("Works", [a * (1 - t) + b * t, d * (1 - t) + c * t], 1.3, 3)
    if s.fine:
        for a, b in zip(p, p[1:] + p[:1]):
            s.quad("Hull", (a - drop, b - drop, b, a) if k > 0 else (b - drop, a - drop, a, b))


def dish(s):
    """Steerable reflector on a gimbal."""
    foot = ((24.5, -10), (24.5, 10), (10.5, 25), (-10.5, 25), (-24.5, 10), (-24.5, -10), (-10.5, -25), (10.5, -25))
    s.loft("Works", [[(x * g, y, z * g) for x, z in foot] for y, g in ((0, 1), (9, 0.8))], (False, True))
    if s.fine:
        gimbal(s)
    s.loft("Hull", [[(x, y, z) for z, y in ((-29.7, 37), (-11, 37), (-15, 53), (-29.7, 53))] for x in (-15, 15)])
    hub = [(-15, 25, 12), (15, 25, 12), (15, 30, -9), (15, 37, -11), (15, 53, -15), (-15, 53, -15), (-15, 37, -11), (-15, 30, -9)]
    rim = [(-40, 10, 60), (40, 10, 60), (66.3, 26, 43), (66.3, 26, 43), (46.6, 141.9, 12), (-46.6, 141.9, 12), (-66.3, 26, 43), (-66.3, 26, 43)]
    hub, rim, focus = np.array(hub, float), np.array(rim, float), np.array((0, 60, 90.0))
    for i in range(8):
        j = (i + 1) % 8
        face = [hub[i], hub[j], rim[j], rim[i]]
        n = np.cross(face[1] - face[0], face[2] - face[0])
        face = face if n @ (focus - face[0]) > 0 else face[::-1]
        s.quad("Steel", [p + unit(focus - p) * 2 for p in face])
        s.quad("Hull", face[::-1])
        if s.fine:
            s.pipe("Works", [hub[i] + unit(focus - hub[i]) * 3, rim[i] + unit(focus - rim[i]) * 2], 1.6, 4)
    if s.fine:
        s.put("Ink", hub[[0, 1, 4, 5]] + (0, 0, 2))
        loop = rim[[0, 1, 2, 4, 5, 6, 0]]
        s.pipe("Hull", loop, 1.8, 4)
        s.pipe("Works", [(0, 45, -4), (0, 62, 40)], 1.5, 4)
        s.glow("red", [(x, 62 + y, 42) for x, y in ngon(3, 6)])


def gimbal(s):
    drum = [(-15, 9), (15, 9), (12, 17), (5, 23), (5, 29), (-5, 29), (-5, 23), (-12, 17)]
    s.loft("Steel", [[(x, y, z) for z, y in drum] for x in (-8.5, 8.5)])
    s.loft("Works", [[(-4, 12, -11), (4, 12, -11), (4, 16, -5), (-4, 16, -5)], [(-4, 37, -26), (4, 37, -26), (4, 37, -17), (-4, 37, -17)]], (False, False))


def beacon(s, poles):
    """Marker masts. Lamp cages replace the flare cards of the original."""
    for x, z, h, r, lamp in poles if s.fine else poles[:1]:
        foot = ((0, 1), (-0.87, -0.5), (0.87, -0.5))
        if s.fine:
            s.loft("Steel", [[(x + r * w * u, y, z + r * w * v) for u, v in foot] for y, w in ((0, 1), (h, 0.25))], (False, False))
        n = 6 if s.fine else 3
        profile = ((h - lamp, 0.1), (h - lamp * 0.3, 1), (h + lamp * 0.6, 1), (h + lamp * 1.2, 0.1))
        profile = profile if s.fine else (profile[0], (h, 1), profile[-1])
        rings = [[(x + a, y, z + b) for a, b in ngon(lamp * w, n)] for y, w in profile]
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                s.put("Signal", (a[j], a[i], b[i], b[j]), ((0.055, 0.43), (0.07, 0.43), (0.07, 0.445), (0.055, 0.445)))


SHORT, TALL, LOW = (5, -1, 17, 1.3, 3.5), (-4, 0, 30, 2, 4.5), (1, -4, 10, 0.9, 2.5)
# Share of small fittings to build, lowest on the modules used most.
DETAIL = {"core": 0.45, "crown": 0.7, "approach_lamps": 0.4, "habitat": 0.2, "coupler": 0.15, "reactor": 0.2, "node": 0.5, "pad": 0.2, "umbilical_end": 0.5, "mast": 0.5}
MODULES = {
    "core": core,
    # The dock trigger volume has no visible surface.
    "dock_volume": lambda s: None,
    "bay": bay,
    "approach_lamps": approach_lamps,
    "crown": crown,
    "mast": mast,
    "dish": dish,
    "truss_a": lambda s: truss(s, 98),
    "truss_b": lambda s: truss(s, 196),
    "truss_c": lambda s: truss(s, 392),
    "rail_a": lambda s: chord(s, 98),
    "rail_b": lambda s: chord(s, 196),
    "rail_c": lambda s: chord(s, 392),
    "cap": cap,
    "cap_pair": lambda s: cap(s, True),
    "habitat": habitat,
    "coupler": coupler,
    "node": node,
    "node_cap": node_cap,
    "elbow_45": lambda s: elbow(s, ELBOW_45),
    "elbow_45v": lambda s: elbow(s, ELBOW_45),
    "elbow_90": lambda s: elbow(s, ELBOW_90),
    "elbow_90v": lambda s: elbow(s, ELBOW_90),
    "umbilical_end": umbilical_end,
    "umbilical": umbilical,
    "reactor": reactor,
    "reactor_core": reactor_core,
    "plasma": plasma,
    "pad": pad,
    "beacon": lambda s: beacon(s, (TALL, SHORT)),
    "beacon_trio": lambda s: beacon(s, (TALL, SHORT, LOW)),
}


def build(name, fine):
    shape = Shape(fine, DETAIL.get(name, 1.0))
    MODULES[name](shape)
    return shape


def place(row):
    """Matrix and origin of one row of the design's module table."""
    x, y, z, yaw, pitch, roll, *scale = row
    return turn((yaw, pitch, roll)) * (scale[0] if scale else 1.0), np.array((x, y, z), float)

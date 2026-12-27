"""Geometry for the Mars backdrop, the exile shuttle and Boo. Metres, Blender axes, nose at -Y."""

from math import cos, pi, sin, tau

import numpy as np

from tools.studio.parts import Kit

MARS_RADIUS = 274.0
MARS_HALO = 287.0
MARS_BULGE = 46.0


class Shape(Kit):
    """A Kit with additional surfaces that carry their own painted UVs."""

    def __init__(self, fine):
        super().__init__(fine)
        self.skins = []

    def skin(self, finish, points, faces, uvs):
        self.skins.append((self.group, finish, np.asarray(points, float), faces, uvs))


# Mars ------------------------------------------------------------------------
def mars(fine):
    """A domed disc facing +Y. Four quarter maps meet along its two diameters."""
    s = Shape(fine)
    s.group = "Planet"
    rings, spokes = (26, 40) if fine else (7, 16)

    def point(r, a):
        x, z = r * cos(a), r * sin(a)
        dome = MARS_BULGE * ((1 - (r / MARS_RADIUS) ** 2 * 0.985) ** 0.5) - 0.45 * MARS_BULGE
        return -x, dome, z

    gutter = 6 / 1024
    for quarter in range(4):
        # Quarters are numbered as a viewer reads them: upper left, upper right, lower left, lower right.
        col, row = quarter % 2, quarter // 2
        start = {(0, 0): pi / 2, (1, 0): 0, (0, 1): pi, (1, 1): 3 * pi / 2}[col, row]
        points, maps = [], []
        for i in range(rings + 1):
            f = (i / rings) ** 0.78 if fine else i / rings
            for j in range(spokes + 1):
                r, a = MARS_RADIUS * f, start + pi / 2 * j / spokes
                points.append(point(r, a))
                x, z = f * cos(a), f * sin(a)
                u, v = (abs(x) if col else 1 - abs(x)), (abs(z) if row == 0 else 1 - abs(z))
                maps.append((gutter + u * (1 - 2 * gutter), gutter + v * (1 - 2 * gutter)))
        faces = []
        n = spokes + 1
        for i in range(rings):
            for j in range(spokes):
                a, b, c, d = i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j
                faces.append((a, c, d) if i == 0 else (a, b, c, d))
        # Seen from +Y the horizontal axis is mirrored, so these loops face the viewer.
        faces = [f[::-1] for f in faces]
        s.skin(f"Mars {quarter + 1}", points, faces, [[maps[i] for i in f] for f in faces])

    s.group = "Atmosphere"
    n = spokes * 4
    points, maps, faces = [], [], []
    rim = point(MARS_RADIUS, 0)[1]
    for k, (r, d) in enumerate(((MARS_RADIUS - 0.4, 0.3), (MARS_RADIUS + 4, -2.5), (MARS_HALO, -6.0))):
        for j in range(n + 1):
            a = tau * j / n
            points.append((-r * cos(a), rim + d, r * sin(a)))
            maps.append((8 * j / n, (0.985, 0.70, 0.015)[k]))
    for k in range(2):
        for j in range(n):
            a = k * (n + 1) + j
            faces.append((a, a + 1, a + n + 2, a + n + 1)[::-1])
    s.skin("Atmosphere", points, faces, [[maps[i] for i in f] for f in faces])
    return s


# Sol shuttle -----------------------------------------------------------------
NOSE = {
    -11.24: ((0.24, 0.72), (0.46, 0.64), (0.56, 0.34), (0.32, -0.6), (0.22, -0.95)),
    -10.95: ((0.44, 0.92), (0.66, 0.86), (0.82, 0.39), (0.5, -1.15), (0.35, -1.5)),
    -10.3: ((0.66, 1.56), (0.95, 1.42), (1.41, 0.55), (0.56, -1.66), (0.46, -1.9)),
    -9.8: ((0.63, 1.92), (1.23, 1.63), (1.49, 0.6), (0.7, -1.5), (0.61, -1.89)),
    -9.2: ((0.73, 2.15), (1.45, 1.84), (1.57, 0.7), (0.78, -1.5), (0.62, -1.89)),
    -8.85: ((0.71, 2.24), (1.48, 1.93), (1.56, 0.7), (0.79, -1.49), (0.62, -1.91)),
}
CORE = {
    -8.9: ((0.72, 2.25), (1.5, 1.94), (1.57, 0.7), (0.8, -1.48), (0.63, -1.92)),
    -8.0: ((0.70, 2.53), (1.60, 2.19), (1.45, 0.94), (0.79, -1.49), (0.62, -1.96)),
    -6.0: ((0.82, 3.11), (1.85, 2.78), (1.45, 1.37), (0.79, -1.49), (0.62, -2.14)),
    -4.5: ((0.91, 3.54), (1.96, 3.07), (1.46, 1.66), (0.79, -1.49), (0.62, -2.22)),
    -2.0: ((0.84, 3.37), (1.84, 2.82), (1.47, 1.82), (1.2, -1.5), (0.8, -2.0)),
    0.0: ((0.79, 3.22), (1.73, 2.63), (1.47, 1.92), (1.2, -1.5), (0.8, -2.0)),
    1.8: ((0.74, 3.10), (1.64, 2.45), (1.47, 2.00), (1.2, -1.5), (0.8, -2.0)),
    3.4: ((0.70, 2.98), (1.55, 2.29), (1.47, 2.07), (1.2, -1.4), (0.8, -1.9)),
    5.4: ((0.67, 1.92), (0.9, 1.90), (1.2, 1.80), (1.0, -1.3), (0.6, -1.8)),
}
TAIL = {
    5.3: ((0.55, 1.92), (0.66, 1.78), (0.62, 0.7), (0.62, -1.2), (0.5, -1.9)),
    6.8: ((0.1, 0.94), (0.36, 0.86), (0.4, 0.66), (0.3, -1.26), (0.2, -1.5)),
    7.6: ((0.05, 0.6), (0.18, 0.5), (0.2, 0.3), (0.16, -1.1), (0.06, -1.26)),
}
WING = {
    -9.1: ((1.5, 0.9), (1.62, 0.93), (2.5, 0.9), (3.7, 0.72), (4.05, 0.3), (4.0, 0.22), (3.5, 0.45), (1.5, 0.5)),
    -8.0: ((1.5, 0.94), (1.71, 0.97), (2.6, 0.92), (3.58, 0.83), (4.28, 0.48), (4.15, 0.26), (3.53, 0.5), (1.4, 0.6)),
    -6.0: ((1.44, 1.37), (1.89, 1.43), (2.95, 1.36), (3.9, 0.98), (4.63, 0.62), (4.69, 0.22), (3.9, 0.5), (1.4, 0.7)),
    -4.0: ((1.44, 1.73), (2.03, 1.83), (3.2, 1.38), (4.57, 0.82), (5.16, 0.42), (5.13, 0.22), (4.3, 0.5), (1.4, 0.7)),
    -2.0: ((1.44, 1.82), (2.03, 1.92), (3.41, 1.40), (5.06, 0.73), (5.42, 0.46), (5.58, 0.22), (4.7, 0.52), (1.4, 0.7)),
    -0.2: ((1.44, 1.92), (2.03, 2.0), (3.95, 1.27), (5.1, 0.84), (5.59, 0.65), (6.05, 0.22), (5.1, 0.5), (1.4, 0.7)),
    0.1: ((1.44, 1.93), (2.03, 2.01), (4.1, 1.22), (4.86, 0.9), (5.21, 0.68), (5.2, 0.5), (4.8, 0.55), (1.4, 0.7)),
    1.8: ((1.44, 2.0), (2.03, 2.1), (3.77, 1.43), (4.37, 1.11), (4.77, 0.76), (4.75, 0.62), (3.9, 0.9), (1.4, 0.8)),
    3.2: ((1.44, 2.06), (2.03, 2.16), (2.99, 1.79), (4.11, 1.19), (4.45, 0.84), (4.43, 0.70), (2.8, 1.25), (1.4, 1.1)),
    4.6: ((1.44, 2.12), (2.03, 2.22), (2.45, 2.03), (3.85, 1.27), (4.12, 0.92), (4.10, 0.78), (2.3, 1.42), (1.5, 1.4)),
    5.8: ((1.56, 2.14), (2.02, 2.24), (2.35, 2.09), (3.6, 1.39), (4.10, 0.62), (4.06, 0.50), (2.3, 1.42), (1.6, 1.86)),
    6.6: ((1.65, 2.14), (2.08, 2.24), (2.35, 2.12), (3.4, 1.52), (4.45, -0.04), (4.40, -0.14), (2.3, 1.38), (1.7, 1.88)),
    8.5: ((1.85, 2.14), (2.2, 2.24), (2.42, 2.13), (3.0, 1.66), (4.11, 0.09), (4.05, 0.0), (2.4, 1.36), (1.9, 1.93)),
    10.7: ((2.1, 2.14), (2.32, 2.23), (2.42, 2.17), (2.75, 1.66), (3.70, 0.25), (3.66, 0.16), (2.66, 1.2), (2.12, 1.98)),
}
POD = {
    -9.85: ((1.7, 0.25), (2.78, 0.44), (3.1, 0.18), (3.24, 0.01), (3.23, -0.7), (2.77, -1.13), (1.5, -1.0)),
    -9.2: ((1.55, 0.67), (3.19, 0.56), (3.5, 0.36), (3.65, 0.25), (3.45, -1.09), (3.3, -1.17), (0.85, -1.46)),
    -8.0: ((1.4, 0.7), (3.53, 0.55), (3.72, 0.26), (3.83, 0.2), (3.7, -0.9), (3.6, -1.09), (0.75, -1.49)),
    -6.0: ((1.4, 0.7), (3.7, 0.5), (3.9, 0.24), (4.08, 0.2), (4.06, -0.5), (3.97, -0.97), (0.75, -1.49)),
    -4.0: ((1.4, 0.7), (3.9, 0.5), (4.1, 0.22), (4.33, 0.16), (4.33, -0.4), (4.31, -0.86), (1.4, -1.46)),
    -2.55: ((1.4, 0.7), (4.3, 0.45), (4.5, 0.18), (4.6, 0.14), (4.6, -0.6), (4.42, -0.99), (1.6, -1.6)),
    -2.3: ((1.4, 0.7), (4.4, 0.4), (4.64, 0.15), (5.25, 0.01), (5.25, -0.69), (4.38, -1.13), (1.7, -1.66)),
    0.0: ((1.4, 0.7), (4.7, 0.33), (4.96, 0.15), (5.25, -0.04), (5.21, -0.7), (4.65, -1.14), (1.8, -1.67)),
    1.8: ((1.4, 0.8), (4.03, 0.57), (4.61, 0.15), (4.87, 0.01), (4.87, -0.69), (4.33, -1.14), (2.1, -1.55)),
    3.2: ((1.4, 1.0), (3.07, 0.82), (4.02, 0.46), (4.53, -0.1), (4.47, -0.73), (4.02, -1.14), (2.3, -1.52)),
    4.6: ((1.5, 1.0), (2.45, 0.93), (3.61, 0.5), (3.95, -0.1), (3.95, -0.75), (3.63, -1.17), (2.35, -1.49)),
    5.75: ((1.6, 0.7), (2.14, 0.7), (2.3, 0.4), (2.4, -0.1), (2.45, -0.8), (2.44, -1.3), (2.35, -1.46)),
}
BELLY = {
    -4.3: ((1.3, -1.3), (4.2, -0.82), (4.3, -0.9), (1.5, -1.50)),
    -2.0: ((1.5, -1.4), (4.27, -0.95), (4.40, -1.17), (1.77, -1.71)),
    0.0: ((1.6, -1.4), (4.5, -0.95), (4.70, -1.17), (1.88, -1.71)),
    1.8: ((1.9, -1.35), (4.2, -0.95), (4.38, -1.17), (2.28, -1.62)),
    3.2: ((2.1, -1.3), (3.9, -0.95), (4.07, -1.17), (2.41, -1.56)),
    5.0: ((2.1, -1.3), (3.2, -1.0), (3.35, -1.22), (2.41, -1.51)),
}
KEEL = {
    -4.75: ((0.79, -1.4), (0.80, -1.52), (0.62, -2.21)),
    -4.1: ((1.7, -1.4), (1.68, -1.62), (1.38, -2.34)),
    -2.9: ((1.73, -1.4), (1.72, -1.66), (0.90, -3.78)),
    0.2: ((1.78, -1.5), (1.80, -1.80), (1.08, -3.78)),
    2.4: ((1.45, -1.5), (1.40, -2.55), (0.98, -3.10)),
    4.6: ((1.0, -1.4), (0.98, -2.27), (0.86, -2.45)),
    6.2: ((0.6, -1.3), (0.60, -1.75), (0.5, -1.95)),
    7.9: ((0.08, -1.1), (0.10, -1.25), (0.05, -1.35)),
}


def section(table, y):
    ys = sorted(table)
    y = min(max(y, ys[0]), ys[-1])
    for a, b in zip(ys, ys[1:]):
        if a <= y <= b:
            t = (y - a) / (b - a)
            return [tuple(p + (q - p) * t for p, q in zip(m, n)) for m, n in zip(table[a], table[b])]
    raise ValueError("Station outside the hull")


def crown(x, y):
    """Height of the wing skin over one plan position."""
    row = section(WING, y)[:5]
    xs, zs = zip(*row)
    return float(np.interp(x, xs, zs))


def mirrored(kit, table, finish, bevel, extra=()):
    """One closed hull from right-hand half sections."""
    rings = []
    for y in sorted({*table, *extra}):
        half = section(table, y)
        rings.append([(x, y, z) for x, z in half] + [(-x, y, z) for x, z in half[::-1]])
    kit.loft(finish, rings, bevel)


def pair(kit, table, finish, bevel, extra=()):
    for sign in (1, -1):
        kit.loft(finish, [[(sign * x, y, z) for x, z in section(table, y)] for y in sorted({*table, *extra})], bevel)


def draped(kit, finish, sign, ys, inner, outer, lift, cols=6):
    """A shallow raised panel that follows the wing skin."""
    points, faces = [], []
    n = cols + 1
    for y in ys:
        a, b = inner(y), outer(y)
        for k in range(n):
            x = a + (b - a) * k / cols
            points.append((sign * x, y, crown(x, y) + lift))
    m = len(points)
    points += [(x, y, z - lift - 0.05) for x, y, z in points]
    for j in range(len(ys) - 1):
        for k in range(cols):
            i = j * n + k
            faces.append((i, i + 1, i + n + 1, i + n))
            faces.append((m + i, m + i + n, m + i + n + 1, m + i + 1))
    border = [k for k in range(n)] + [j * n + cols for j in range(1, len(ys))]
    border += [(len(ys) - 1) * n + k for k in range(cols - 1, -1, -1)] + [j * n for j in range(len(ys) - 2, 0, -1)]
    for a, b in zip(border, border[1:] + border[:1]):
        faces.append((a, m + a, m + b, b))
    kit.raw(finish, points, faces)


def through(points):
    ys, xs = zip(*points)
    return lambda y: float(np.interp(y, ys, xs))


def shuttle(fine):
    k = Shape(fine)
    soft = 0.045
    k.group = "Forward hull"
    mirrored(k, NOSE, "Alloy", 0.06)
    # The grey cap runs up onto the brow, as a separate armoured plate.
    k.loft("Alloy", [[(-w, y, z), (w, y, z), (w, y, z - 0.1), (-w, y, z - 0.1)]
                     for y, w, z in ((-8.95, 0.72, 2.28), (-6.9, 0.52, 2.91))], 0.02)
    k.lathe("Ink", (0, -11.12, 0.30), "y", [(0.1, 0.30), (-0.17, 0.33), (-0.17, 0.20), (0.02, 0.17)], 40)
    k.drum("Glass", (0, -11.12, 0.30), 0.21, 0.12, "y", 0, 32)
    k.ring("Pearl", (0, -11.27, 0.30), 0.39, 0.31, 0.08, "y", 0.012, 40)

    k.group = "Spine"
    mirrored(k, CORE, "Hull", soft)
    mirrored(k, TAIL, "Hull", soft)
    mirrored(k, KEEL, "Hull", soft)
    pair(k, BELLY, "Hull", 0.03)

    k.group = "Lifting body"
    pair(k, POD, "Navy", soft)
    # Close stations keep the twisted skin on the ruled surface that the raised panels follow.
    pair(k, WING, "Navy", 0.035, np.linspace(-9.1, 10.7, 67 if fine else 23).round(3).tolist())

    ys = [-6.75, -6.0, -5.2, -4.0, -3.0, -2.0, -1.4, -0.8, -0.2, 0.1]
    aft = [0.1, 0.9, 1.8, 2.5, 3.2, 3.9, 4.6, 5.2, 5.8, 6.6, 7.5, 8.5, 9.6, 10.7]
    edge = through(((-6.75, 1.95), (-4.0, 3.55), (-1.4, 3.98), (-0.2, 2.75), (0.1, 2.05)))
    for sign in (1, -1):
        draped(k, "Ink", sign, ys, lambda y: 1.46, lambda y: edge(y) + 0.10, 0.05)
        draped(k, "Hull", sign, ys, lambda y: 1.44, edge, 0.09)
        draped(k, "Hull", sign, aft, lambda y: section(WING, y)[0][0] + 0.02,
               lambda y: section(WING, y)[1][0] + 0.10, 0.05, 3)

    if fine:
        k.group = "Panel outlines"
        for sign in (1, -1):
            for shift in (0.32, 0.62):
                inner = through(((-5.6, 2.3 - shift * 0.2), (-3.9, 3.42 - shift), (-1.6, 3.8 - shift), (-0.7, 2.9 - shift)))
                draped(k, "Ink", sign, [-5.6, -4.8, -3.9, -3.0, -2.0, -1.6, -1.1, -0.7], inner, lambda y, f=inner: f(y) + 0.035, 0.10, 1)
        k.group = "Dorsal fittings"
        k.box("Alloy", (0, -2.75, 3.43), (0.86, 1.22, 0.12), 0.03)
        k.box("Machinery", (0, -2.75, 3.475), (0.62, 0.95, 0.06), 0.01)
        for y, z in ((0.55, 3.21), (2.15, 3.09)):
            k.box("Hull", (0, y, z), (0.92, 1.1, 0.09), 0.03)
            k.box("Ink", (0, y, z + 0.045), (0.7, 0.86, 0.012), 0)
            k.box("Hull", (0.09, y, z + 0.055), (0.46, 0.8, 0.05), 0.02)
        k.box("Hull", (0, -4.05, 3.52), (0.8, 0.62, 0.08), 0.03)
        for sign in (1, -1):
            x = sign * 1.36
            k.lathe("Hull", (x, -2.35, 3.0), "y", [(-0.9, 0.10), (-0.72, 0.23), (0.3, 0.2), (0.9, 0.05)], 20, 0, False)
            k.lathe("Ink", (x, -3.27, 3.0), "y", [(0.02, 0.14), (0.02, 0.05), (0.10, 0.05), (0.10, 0.14)], 16)
    else:
        k.group = "Dorsal fittings"
        k.box("Machinery", (0, -2.75, 3.45), (0.7, 1.05, 0.1))

    k.group = "Side bays"
    for sign in (1, -1):
        for a, b in ((-3.55, -2.65), (-2.05, 3.0), (3.2, 4.5)):
            xa = max(x_at(a), x_at(a + 0.05))
            xb = x_at(b)
            ring = lambda y, x, d: [(sign * (x + d), y, -0.62), (sign * (x + d), y, -0.10), (sign * (x - 0.2), y, -0.10), (sign * (x - 0.2), y, -0.62)]
            k.loft("Machinery", [ring(a, xa, 0.035), ring((a + b) / 2, x_at((a + b) / 2), 0.045), ring(b, xb, 0.035)], 0)
            if fine:
                for z in (-0.08, -0.64):
                    k.beam("Alloy", (sign * (xa + 0.02), a, z), (sign * (x_at((a + b) / 2) + 0.03), (a + b) / 2, z), 0.09, 0.05, 0.012)
                    k.beam("Alloy", (sign * (x_at((a + b) / 2) + 0.03), (a + b) / 2, z), (sign * (xb + 0.02), b, z), 0.09, 0.05, 0.012)
        for y in (-7.5, -6.85, -4.9, -4.25):
            x = x_at(y)
            if fine:
                k.box("Alloy", (sign * x, y, -0.32), (0.10, 0.52, 0.36), 0.02)
            k.box("Glass", (sign * (x + 0.025), y, -0.32), (0.09, 0.42, 0.26), 0.012)
        k.box("Signal", (sign * 5.92, -0.36, 0.30), (0.14, 0.34, 0.10), 0.02)
        k.box("Signal", (sign * 3.93, -8.75, 0.31), (0.12, 0.3, 0.07), 0.015)

    k.group = "Intakes"
    for sign in (1, -1):
        c = (sign * 2.35, -9.95, -0.17)
        k.lathe("Alloy", c, "y", [(0.35, 0.78), (-0.12, 0.74), (-0.24, 0.62), (-0.2, 0.44), (0.12, 0.38), (0.35, 0.38)], 48)
        k.drum("Ink", (c[0], -9.78, c[2]), 0.45, 0.1, "y", 0, 32)
        k.drum("Alloy", (c[0], -9.92, c[2]), 0.09, 0.3, "y", 0.02, 16)
        for reach, spread in ((1.12, 1), (-0.98, 1)):
            x = c[0] + sign * reach
            k.loft("Alloy", [[(c[0] + sign * reach * 0.52, y, c[2] - 0.2), (c[0] + sign * reach * 0.52, y, c[2] + 0.2),
                              (x, y + 0.12, c[2] + 0.62 * spread), (x, y + 0.12, c[2] - 0.72 * spread)] for y in (-9.98, -9.6)], 0.03)
        if fine:
            for i in range(3):
                a = tau * i / 3 + pi / 2
                k.beam("Alloy", (c[0], -9.92, c[2]), (c[0] + 0.42 * cos(a), -9.9, c[2] + 0.42 * sin(a)), 0.07, 0.06, 0.01)
                arc = [tau * i / 3 + pi / 6 + (j / 10 - 0.5) * 1.55 for j in range(11)]
                k.loft("Pearl", [[(c[0] + r * cos(a), y, c[2] + r * sin(a)) for r, y in ((0.52, -10.18), (0.66, -10.165), (0.66, -10.08), (0.52, -10.1))] for a in arc], 0.01)

    k.group = "Chin grille"
    # The sloped face between the forward keel and its lowest edge.
    def chin(u, t, lift):
        w = 0.62 + 0.42 * (1 - t)
        y, z = -4.03 + 1.0 * t, -2.45 - 1.17 * t
        n = (0, -0.76, -0.65)
        return u * w, y + n[1] * lift, z + n[2] * lift
    k.loft("Ink", [[chin(-0.86, 0.08, d), chin(0.86, 0.08, d), chin(0.86, 0.92, d), chin(-0.86, 0.92, d)] for d in (-0.1, 0.03)])
    if fine:
        for i in range(7):
            t = 0.14 + 0.72 * i / 6
            k.beam("Alloy", chin(-0.82, t, 0.05), chin(0.82, t, 0.05), 0.055, 0.045, 0.01)
        for a, b in (((-0.9, 0.05), (0.9, 0.05)), ((0.9, 0.05), (0.9, 0.95)), ((0.9, 0.95), (-0.9, 0.95)), ((-0.9, 0.95), (-0.9, 0.05))):
            k.beam("Hull", chin(*a, 0.04), chin(*b, 0.04), 0.1, 0.09, 0.02)
        for sign in (1, -1):
            for i in range(6):
                k.box("Ink", (sign * 3.75, -0.1 + i * 0.17, -1.365), (0.55, 0.09, 0.07), 0)
                k.box("Ink", (sign * (2.0 + i * 0.17), -7.1, -1.34 + i * 0.026), (0.09, 0.42, 0.05), 0)

    k.group = "Engines"
    for sign in (1, -1):
        for z, foot in ((0.94, 1), (-1.04, -1)):
            x = sign * (1.30 if z > 0 else 1.29)
            hexagon = [(cos(tau * i / 6), sin(tau * i / 6)) for i in range(6)]
            k.loft("Machinery", [[(x + a * r, y, z + b * r * 0.98) for a, b in hexagon] for y, r in ((4.9, 1.04), (5.6, 1.1), (7.55, 1.06), (8.45, 0.97))], 0.05)
            k.lathe("Alloy", (x, 0, z), "y", [(7.5, 1.0), (7.5, 1.13), (7.72, 1.13), (7.84, 1.0)], 36, 0.015)
            k.lathe("Alloy", (x, 0, z), "y", [(8.4, 1.0), (8.55, 1.02), (9.6, 0.62), (10.05, 0.61), (10.2, 0.47), (10.35, 0.5),
                                              (10.8, 0.72), (11.45, 0.88), (11.7, 0.86), (11.7, 0.78), (11.2, 0.70), (10.7, 0.50), (10.45, 0.12), (8.4, 0.12)], 48)
            if fine:
                for y, r in ((8.85, 0.98), (9.12, 0.88), (9.4, 0.78), (10.62, 0.70), (10.95, 0.83), (11.25, 0.89)):
                    k.ring("Ink" if y < 10 else "Alloy", (x, y, z), r, r - 0.09, 0.07, "y", 0.012, 40)
            for i in range(6):
                a = tau * (i + 0.5) / 6
                k.beam("Copper", (x + 0.97 * cos(a), 5.7, z + 0.95 * sin(a)), (x + 0.94 * cos(a), 7.4, z + 0.92 * sin(a)), 0.13, 0.11, 0.02)
            plume(k, (x, 0, z))

    k.group = "Service badge"
    for sign in (1, -1):
        rows, cols = (9, 7) if fine else (3, 3)
        points, maps, faces = [], [], []
        # Laid flat on the outer rear panel. Wing tips point up the slope on either side.
        for j in range(rows):
            y = 6.75 + 1.9 * j / (rows - 1)
            a, b = section(WING, y)[3], section(WING, y)[4]
            for i in range(cols):
                t = 0.02 + 0.80 * i / (cols - 1)
                x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                points.append((sign * (x + 0.024), y, z + 0.018))
                along = j / (rows - 1)
                maps.append((along if sign > 0 else 1 - along, 1 - i / (cols - 1)))
        for j in range(rows - 1):
            for i in range(cols - 1):
                q = (j * cols + i, j * cols + i + 1, (j + 1) * cols + i + 1, (j + 1) * cols + i)
                faces.append(q if sign > 0 else q[::-1])
        k.skin("Badge", points, faces, [[maps[i] for i in f] for f in faces])
    return k


def x_at(y):
    """Outermost flank of the lower body at one station."""
    row = section(POD, y)
    return max(row[3][0], row[4][0])


def plume(k, c):
    n = 24 if k.fine else 6
    rows = ((10.75, 0.44, 0.02), (11.7, 0.60, 0.12), (12.3, 0.62, 0.22), (14.4, 0.49, 0.6), (16.4, 0.34, 0.95), (16.66, 0.14, 0.985))
    points, maps, faces = [], [], []
    for y, r, v in rows:
        for i in range(n + 1):
            a = tau * i / n
            points.append((c[0] + r * cos(a), y, c[2] + r * sin(a)))
            maps.append((2 * i / n, v))
    for j in range(len(rows) - 1):
        for i in range(n):
            a = j * (n + 1) + i
            faces.append((a, a + n + 1, a + n + 2, a + 1)[::-1])
    last = (len(rows) - 1) * (n + 1)
    faces.append(tuple(last + i for i in range(n))[::-1])
    k.skin("Drive", points, faces, [[maps[i] for i in f] for f in faces])


# Boo -------------------------------------------------------------------------
HELMET = (0.0, -0.01, 0.88)


def sphere(az, el, r, center=HELMET):
    return (center[0] + r * sin(az) * cos(el), center[1] - r * cos(az) * cos(el), center[2] + r * sin(el))


def visor_edge(a):
    """Rounded octagonal opening in azimuth and elevation."""
    p = 3.6
    d = (abs(cos(a)) ** p + abs(sin(a)) ** p) ** (-1 / p)
    return 0.98 * d * cos(a), 0.06 + 0.60 * d * sin(a)


def boo(fine):
    k = Shape(fine)
    k.group = "Suit"
    n = 40 if fine else 12

    def oval(z, w, d, y=0.0, p=2.5):
        out = []
        for i in range(n):
            a = tau * (i + 0.5) / n
            c, s = cos(a), sin(a)
            r = (abs(c) ** p + abs(s) ** p) ** (-1 / p)
            out.append((w * r * c, y + d * r * s, z))
        return out

    body = ((-0.86, 0.46, 0.42), (-0.835, 0.62, 0.57), (-0.76, 0.75, 0.69), (-0.62, 0.83, 0.755), (-0.38, 0.865, 0.785),
            (-0.1, 0.87, 0.79), (0.12, 0.82, 0.745), (0.27, 0.72, 0.64), (0.37, 0.58, 0.50), (0.44, 0.40, 0.34))
    k.loft("Suit", [oval(*row) for row in body])
    k.group = "Joint rings"
    if fine:
        for z, w, d in ((-0.66, 0.835, 0.755), (0.02, 0.845, 0.77)):
            k.loft("Trim", [oval(z + dz, w + e, d + e) for dz, e in ((-0.03, 0.0), (-0.022, 0.025), (0.022, 0.025), (0.03, 0.0))])

    k.group = "Helmet"
    around, bands = (56, 18) if fine else (16, 5)
    # Shell: strips from the visor frame around to the back pole.
    rings = []
    for j in range(bands + 1):
        t = j / bands
        ring = []
        for i in range(around):
            a = tau * i / around
            u, v = visor_edge(a)
            f = np.array(sphere(u, v, 1.0, (0, 0, 0)))
            back = np.array([0, 1.0, 0.0])
            # Turn each edge direction smoothly toward the back of the helmet.
            angle = np.arccos(np.clip(f @ back, -1, 1))
            q = (np.sin((1 - t) * angle) * f + np.sin(t * angle) * back) / np.sin(angle)
            ring.append(tuple(np.array(HELMET) + 0.845 * q * (1, 1, 0.995)))
        rings.append(ring)
    points = [p for ring in rings[:-1] for p in ring] + [rings[-1][0]]
    faces = []
    for j in range(bands - 1):
        for i in range(around):
            q = (i + 1) % around
            faces.append((j * around + i, (j + 1) * around + i, (j + 1) * around + q, j * around + q))
    tip = len(points) - 1
    faces += [((bands - 1) * around + i, tip, (bands - 1) * around + (i + 1) % around) for i in range(around)]
    uvs = [[(points[i][0] * 0.6, points[i][2] * 0.6 + points[i][1] * 0.2) for i in f] for f in faces]
    k.skin("Shell", points, *outward(points, faces, uvs, HELMET))
    # Visor frame.
    m = around
    rim = []
    for r, grow in ((0.80, 0.985), (0.868, 0.985), (0.878, 1.03), (0.862, 1.085), (0.80, 1.085)):
        ring = []
        for i in range(m):
            u, v = visor_edge(tau * i / m)
            ring.append(sphere(u * grow, 0.06 + (v - 0.06) * grow, r))
        rim.append(ring)
    k.loft("Trim", rim, 0, True)

    def patch(finish, r, grow):
        rows = 12 if fine else 3
        pts, maps, polys = [sphere(0, 0.06, r)], [(0.5, 0.5)], []
        for j in range(1, rows + 1):
            for i in range(m):
                u, v = visor_edge(tau * i / m)
                f = j / rows * grow
                pts.append(sphere(u * f, 0.06 + (v - 0.06) * f, r))
                maps.append((0.5 + u * f / 2.3, 0.5 + (v - 0.06) * f / 1.6))
        for i in range(m):
            q = (i + 1) % m
            polys.append((0, 1 + i, 1 + q))
            for j in range(rows - 1):
                a, b = 1 + j * m, 1 + (j + 1) * m
                polys.append((a + i, b + i, b + q, a + q))
        tex = [[maps[i] for i in f] for f in polys]
        k.skin(finish, pts, *outward(pts, polys, tex, HELMET))

    patch("Face", 0.775, 1.03)
    patch("Glass", 0.852, 1.0)
    if fine:
        for sign in (1, -1):
            k.lathe("Trim", (sign * 0.80, 0.03, 0.88), "x", [(-0.06, 0.18), (0.055, 0.18), (0.075, 0.15), (0.075, 0.05), (-0.06, 0.05)], 28)
            k.drum("Shell", (sign * 0.865, 0.03, 0.88), 0.085, 0.05, "x", 0.012, 20)
        k.beam("Shell", (0, 0.02, 1.695), (0, 0.42, 1.60), 0.10, 0.05, 0.02)

    k.group = "Collar"
    k.lathe("Trim", (0, 0, 0), "z", [(0.10, 0.50), (0.12, 0.66), (0.19, 0.71), (0.27, 0.67), (0.28, 0.5)], 48, 0, True, 0.94)

    k.group = "Arms"
    for sign in (1, -1):
        def limb(rows, finish="Suit"):
            sides = 16 if fine else 6
            rings = []
            for i, (p, r) in enumerate(rows):
                a, b = np.array(rows[max(i - 1, 0)][0]), np.array(rows[min(i + 1, len(rows) - 1)][0])
                axis = (b - a) / np.linalg.norm(b - a)
                side = np.cross(axis, (0, 1, 0))
                side /= np.linalg.norm(side)
                up = np.cross(side, axis)
                rings.append([tuple(np.array(p) + r * (side * cos(tau * j / sides) + up * sin(tau * j / sides))) for j in range(sides)])
            k.loft(finish, rings)

        limb([((sign * 0.62, 0, 0.30), 0.24), ((sign * 0.80, 0, 0.36), 0.235), ((sign * 0.90, 0, 0.42), 0.19)])
        limb([((sign * 0.86, 0, 0.395), 0.205), ((sign * 0.90, 0, 0.415), 0.215), ((sign * 0.935, 0, 0.43), 0.205)], "Trim")
        limb([((sign * (0.88 + 0.02), 0, 0.42), 0.13), ((sign * 0.95, 0, 0.44), 0.19), ((sign * 1.02, 0, 0.46), 0.195), ((sign * 1.09, 0, 0.475), 0.15), ((sign * 1.12, 0, 0.48), 0.06)])
        for tip in ((1.20, 0.80), (1.285, 0.49), (1.24, 0.185)):
            a, b = np.array([sign * 1.0, 0, 0.46]), np.array([sign * tip[0], -0.02, tip[1]])
            limb([(tuple(a + (b - a) * t), r) for t, r in ((0.0, 0.09), (0.45, 0.105), (0.8, 0.108), (1.0, 0.09), (1.13, 0.05), (1.17, 0.015))])

    k.group = "Control box"
    k.box("Trim", (0, -0.79, -0.17), (0.76, 0.12, 0.62), 0.035)
    k.box("Suit", (0, -0.835, -0.17), (0.66, 0.10, 0.52), 0.025)
    k.box("Trim", (0, -0.875, -0.17), (0.54, 0.05, 0.41), 0.012)
    k.box("Shell", (-0.15, -0.90, -0.17), (0.14, 0.05, 0.33), 0.018)
    for i in range(4):
        k.box("Lamp" if i == 0 else "Shell", (0.11, -0.90, -0.045 - i * 0.083), (0.24, 0.04, 0.036), 0.010)

    k.group = "Life support"
    side = [(0.40, -0.62), (1.02, -0.62), (1.08, -0.54), (1.08, 0.30), (0.92, 0.53), (0.40, 0.53)]
    k.loft("Pack", [[(x, y, z) for y, z in side] for x in (-0.385, 0.385)], 0.03)
    k.box("Trim", (0, 0.74, -0.63), (0.72, 0.62, 0.05), 0.015)
    if fine:
        for x in (-0.18, 0.18):
            k.box("Trim", (x, 1.085, 0.17), (0.29, 0.03, 0.18), 0.012)
            for i in range(4):
                k.box("Pack", (x, 1.10, 0.112 + i * 0.038), (0.25, 0.025, 0.017), 0.004)
        k.box("Trim", (-0.18, 1.085, -0.13), (0.29, 0.03, 0.34), 0.012)
        for i in range(3):
            k.box("Trim", (0.18, 1.085, -0.02 - i * 0.115), (0.29, 0.03, 0.085), 0.012)
        k.box("Trim", (0, 1.085, -0.43), (0.65, 0.03, 0.20), 0.012)
        k.box("Lamp", (0.27, 1.10, -0.02), (0.05, 0.03, 0.035), 0.006)
        for x in (-0.2, 0.2):
            k.lathe("Shell", (x, 0.71, 0.55), "z", [(-0.06, 0.10), (0.05, 0.10), (0.09, 0.07), (0.09, 0.0)], 24, 0, False)
        for sign in (1, -1):
            # Ribbed hoses from the pack to the collar.
            for t in np.linspace(0, 1, 15):
                a = t * pi * 0.52
                p = (sign * (0.36 + 0.30 * sin(a)), 0.62 - 0.50 * t, 0.26 + 0.12 * sin(t * pi))
                k.ring("Trim", p, 0.062, 0.02, 0.042, "y", 0.006, 16)
    return k


def outward(points, faces, uvs, center):
    """Order loops so that every face looks away from a common center."""
    out, tex = [], []
    c = np.array(center)
    for f, t in zip(faces, uvs):
        p = [np.array(points[i]) for i in f]
        if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), sum(p) / len(p) - c) < 0:
            f, t = f[::-1], t[::-1]
        out.append(f)
        tex.append(t)
    return out, tex

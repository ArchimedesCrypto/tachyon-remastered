"""Geometry of the severed Sistine Chapel roof. Pure NumPy, imported by host and Blender.

The authoring frame has X across the nave, Y along it and Z up, with the cut plane at
Z=0. `place` lays the finished block on its side in the attitude it has in the mission.
"""

from math import cos, pi, sin

import numpy as np

SPAN, LENGTH = 54.8, 135.0
COLS, ROWS = 2, 4
GUTTER = (8 / 768, 8 / 1024)

OUT, IN = 25.0, 20.75
SOUTH, NORTH = -35.01, 94.99
INNER = (-30.76, 90.74)
EAVES, RIDGE, SPRING = 12.83, 27.83, 7.86
FINIAL_Y = -34.98
# Unrolled arc, distance from the wall face, height. Shared by the side and end coves.
SIDE = ((27.4, 20.75, 7.86), (22.53, 20.75, 12.73), (17.02, 16.59, 16.33), (6.23, 6.23, 19.36), (3.2, 3.2, 19.36))
END = ((0, 0, 7.86), (4.87, 0, 12.73), (10.2, 3.91, 16.33), (19.0, 12.15, 19.36), (22.0, 15.0, 19.36))

# Torn lower edges, (along, height). None marks a window opening.
WEST = (
    ((-35.01, 0), (-21.99, -1.75), (-11.21, 0.92), (-2.12, 1.15)),
    ((7.82, -2.11), (29.99, -0.37), (35.84, 0.66)),
    ((45.89, 4.4), (70.87, 0), (94.99, 0)),
)
EAST = (
    ((-35.01, 0), (-14.99, -2.9), (-2.04, 0.59)),
    ((10.05, -2.16), (29.99, 1.29), (35.91, 2.57)),
    ((45.85, 0), (56.84, 1.36), (69.98, 4.98), (94.99, 0)),
)
GABLES = (
    (((-25, 0), (-3.57, 2.49), (25, 0)), ((-25, 0), (-5.77, 5.16), (8.16, 6.4), (25, 0))),
    (((-25, 0), (-6.27, 4.52), (11.57, 5.71), (25, 0)), ((-25, 0), (-9.65, 3.83), (1.46, 5.98), (11.1, 6.55), (25, 0))),
)

ROLL = np.array([[-0.258819, 0, -0.9659258], [0, 1, 0], [0.9659258, 0, -0.258819]])
RETAIL = np.array([10.403, 0.0, 29.886])
RECENTER = np.array([10.4, -29.07, -28.6])


def place(points):
    """Local block to the recentred mission attitude, in Blender axes."""
    return np.asarray(points, float) @ ROLL.T + RETAIL + RECENTER


def chaikin(rows, times):
    """Round an open profile while keeping its painted arc coordinate."""
    rows = np.asarray(rows, float)
    for _ in range(times):
        a, b = rows[:-1], rows[1:]
        cut = np.stack([a * 0.75 + b * 0.25, a * 0.25 + b * 0.75], 1).reshape(-1, rows.shape[1])
        rows = np.concatenate([rows[:1], cut[1:-1], rows[-1:]])
    return rows


def grit(x, y, seed=0):
    """Smooth deterministic noise in about [-1, 1], the same wherever two pieces meet."""
    total = 0.0
    for k, (f, a) in enumerate(((0.55, 0.5), (1.27, 0.32), (2.9, 0.18))):
        s = seed * 1.7 + k * 2.3
        total += a * sin(f * 2.1 * x + 1.9 * sin(f * 1.3 * y + s) + s) * cos(f * 1.7 * y + 1.4 * sin(f * 0.9 * x - s))
    return total * 1.7


def lerp(path, t):
    xs, zs = zip(*path)
    return float(np.interp(t, xs, zs))


def arch(left, right):
    """Jamb foot to jamb foot over one window: the intrados as (along, height) points."""
    (a, foot_a), (b, foot_b) = left, right
    mid, half = (a + b) / 2, (b - a) / 2
    rise = SPRING - 5.65
    curve = [(mid - half * cos(pi * i / 14), 5.65 + rise * sin(pi * i / 14)) for i in range(15)]
    return [(a, foot_a), *curve, (b, foot_b)]


def runs(wall, step):
    """Split a torn edge into resampled broken runs and the windows between them."""
    result = []
    for i, part in enumerate(wall):
        ys = set()
        for (a, _), (b, _) in zip(part, part[1:]):
            n = max(1, round((b - a) / step))
            ys.update(round(a + (b - a) * k / n, 4) for k in range(n + 1))
        if i == 0:
            ys.add(INNER[0])
        if i == len(wall) - 1:
            ys.add(INNER[1])
        result.append(("torn", [(y, lerp(part, y)) for y in sorted(ys)]))
        if i + 1 < len(wall):
            result.append(("arch", arch(part[-1], wall[i + 1][0])))
    return result


class Block:
    def __init__(self, fine):
        self.fine = fine
        self.skins = []

    def skin(self, group, finish, points, faces, uvs):
        """Explicit surface. Faces are wound counterclockwise seen from outside."""
        if faces:
            self.skins.append((group, finish, place(points), faces, uvs))

    def grid(self, group, finish, points, uvs, flip=False):
        rows, cols = len(points), len(points[0])
        flat = [p for row in points for p in row]
        maps = [t for row in uvs for t in row]
        faces = []
        for r in range(rows - 1):
            for c in range(cols - 1):
                i = r * cols + c
                f = (i, i + 1, i + cols + 1, i + cols)
                faces.append(f[::-1] if flip else f)
        self.skin(group, finish, flat, faces, [[maps[i] for i in f] for f in faces])

    # Ceiling ---------------------------------------------------------------
    def vault(self):
        times = 3 if self.fine else 1
        side = chaikin(SIDE, times)
        end = chaikin(END, times)
        left = [(-s, -x, z) for s, x, z in side]
        across = left + [(0.0, 0.0, 19.36)] + [(s, x, z) for s, x, z in side[::-1]]
        near = [(t, INNER[0] + d, z) for t, d, z in end]
        far = [(LENGTH - t, INNER[1] - d, z) for t, d, z in end[::-1]]
        inner = [33.75, 67.5, 101.25]
        if self.fine:
            inner = sorted({*inner, 45.0, 56.25, 78.75, 90.0, 112.0})
        a, b = near[-1], far[0]
        middle = [(t, a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0]), 19.36) for t in inner]
        along = near + middle + far
        for row in range(ROWS):
            for col in range(COLS):
                s0, s1 = (col - 1) * SPAN / 2, col * SPAN / 2
                t0, t1 = row * LENGTH / ROWS, (row + 1) * LENGTH / ROWS
                xs = [p for p in across if s0 - 1e-6 <= p[0] <= s1 + 1e-6]
                ys = [p for p in along if t0 - 1e-6 <= p[0] <= t1 + 1e-6]
                points, faces, uvs = [], [], []
                for t, y, zt in ys:
                    for s, x, zs in xs:
                        points.append((x, y, min(zs, zt)))

                def uv(s, t):
                    u, v = (s - s0) / (s1 - s0), (t - t0) / (t1 - t0)
                    return (GUTTER[0] + u * (1 - 2 * GUTTER[0]), 1 - (GUTTER[1] + v * (1 - 2 * GUTTER[1])))

                n = len(xs)
                for j in range(len(ys) - 1):
                    for i in range(n - 1):
                        q = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)]
                        ids = [r * n + c for r, c in q]
                        # Follow the groin so that the painted pendentives fold exactly on it.
                        own = [xs[c][2] - ys[r][2] for r, c in q]
                        turn = abs(own[0]) + abs(own[2]) > abs(own[1]) + abs(own[3])
                        split = ((1, 2, 3), (1, 3, 0)) if turn else ((0, 1, 2), (0, 2, 3))
                        for tri in split:
                            p = np.array([points[ids[k]] for k in tri])
                            if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) < 1e-6:
                                continue
                            faces.append(tuple(ids[k] for k in tri))
                            uvs.append([uv(xs[q[k][1]][0], ys[q[k][0]][0]) for k in tri])
                self.skin("Fresco vault", f"Fresco {row * COLS + col + 1}", points, faces, uvs)

    # Shell -----------------------------------------------------------------
    def torn(self, x, y, z):
        return z + (0.34 * grit(x, y) if self.fine else 0)

    def stucco(self, a, z):
        return a / 14, z / 14

    def drape(self, a, z):
        """Lower half of the masonry atlas: painted hangings between pilasters."""
        v = np.clip((z + 3.2) / (SPRING + 3.2), 0, 1)
        return a / 11, 0.008 + 0.484 * float(v)

    def rubble(self, a, d):
        return a / 9, 0.508 + 0.484 * d

    def side_wall(self, sign, wall):
        outer, inner = sign * OUT, sign * IN
        name = "East" if sign > 0 else "West"
        steps = 6 if self.fine else 1
        for kind, path in runs(wall, 1.15 if self.fine else 40):
            torn = kind == "torn"

            def foot(x, y, z):
                return self.torn(x, y, z) if torn else z

            for x, top, finish, chart, turn in (
                (outer, EAVES, "Stucco", self.stucco, sign < 0),
                (inner, SPRING, "Masonry", self.drape, sign > 0),
            ):
                body = path if torn else path[1:-1]
                low = [(x, y, foot(x, y, z)) for y, z in body]
                rows = [low, [(x, y, top) for y, _ in body]]
                self.grid(name + (" wall" if x == outer else " dado"), finish, rows,
                          [[chart(p[1], p[2]) for p in row] for row in rows], flip=turn)
            across = [inner + (outer - inner) * k / steps for k in range(steps + 1)]
            rows, maps = [], []
            for i, (y, z) in enumerate(path):
                foots = i in (0, len(path) - 1)
                row = [(x, y, foot(x, y, z) if torn or not foots else self.torn(x, y, z)) for x in across]
                rows.append(row)
                if torn:
                    maps.append([self.rubble(y, k / steps) for k in range(steps + 1)])
                else:
                    run = sum(np.hypot(*np.subtract(path[k + 1], path[k])) for k in range(i))
                    maps.append([(run / 14, x / 14) for x in across])
            self.grid(name + (" torn edge" if torn else " window reveal"), "Masonry" if torn else "Stucco",
                      rows, maps, flip=sign > 0)

    def gable(self, index):
        y0, y1 = (SOUTH, INNER[0]) if index == 0 else (NORTH, INNER[1])
        sign = -1 if index == 0 else 1
        outer, inner = GABLES[index]
        step = 1.15 if self.fine else 40
        xs = {-25.0, -20.75, 0.0, 20.75, 25.0}
        for path in (outer, inner):
            xs.update(float(x) for x, _ in path if abs(x) < 20.75)
        if self.fine:
            xs.update(np.linspace(-20.75, 20.75, round(41.5 / step)).round(4))
        xs = sorted(xs)

        def foot(x, path, y):
            return self.torn(x, y, lerp_foot(x, path, y, index))

        def roof(x):
            return RIDGE - (RIDGE - EAVES) * abs(x) / OUT

        low = [(x, y0, foot(x, outer, y0)) for x in xs]
        high = [(x, y0, roof(x)) for x in xs]
        self.grid("Gable", "Stucco", [low, high], [[self.stucco(p[0], p[2]) for p in r] for r in (low, high)], flip=sign > 0)
        span = [x for x in xs if abs(x) <= IN + 1e-6]
        low = [(x, y1, foot(x, inner, y1)) for x in span]
        high = [(x, y1, SPRING) for x in span]
        self.grid("Gable dado", "Masonry", [low, high], [[self.drape(p[0], p[2]) for p in r] for r in (low, high)], flip=sign < 0)
        steps = 6 if self.fine else 1
        rows, maps = [], []
        for k in range(steps + 1):
            f = k / steps
            y = y1 + (y0 - y1) * f
            base = [(1 - f) * lerp_foot(x, inner, y1, index) + f * lerp_foot(x, outer, y0, index) for x in span]
            rows.append([(x, y, self.torn(x, y, z)) for x, z in zip(span, base)])
            maps.append([self.rubble(x, f) for x in span])
        self.grid("Gable torn edge", "Masonry", rows, maps, flip=sign > 0)

    def roof(self):
        slope = float(np.hypot(OUT, RIDGE - EAVES))
        nx, nz = (RIDGE - EAVES) / slope, OUT / slope
        rolls = 130 if self.fine else 1
        cuts = 6 if self.fine else 1
        ys = [SOUTH + (NORTH - SOUTH) * i / (rolls * cuts) for i in range(rolls * cuts + 1)]
        rng = np.random.default_rng(1477)
        for sign in (-1, 1):
            # Every roll starts from its own painted column and course, so the map never repeats in rows.
            column, course = rng.integers(0, 10, rolls), rng.integers(0, 8, rolls)
            points, faces, uvs = [], [], []
            for f in (0.0, 1.012):
                for i, y in enumerate(ys):
                    # Alternating pans and barrel covers, one metre from roll to roll.
                    h = 0.15 * abs(sin(pi * i / cuts)) ** 0.7 if self.fine else 0.09
                    points.append((sign * (OUT * f + nx * h), y, RIDGE - (RIDGE - EAVES) * f + nz * h))
            for i in range(rolls * cuts):
                face = (i + len(ys), i + len(ys) + 1, i + 1, i)
                k = i // cuts
                a, b = (i % cuts) / cuts, (i % cuts + 1) / cuts
                if self.fine:
                    a, b = (column[k] + a) / 10, (column[k] + b) / 10
                else:
                    a, b = 0.0, (NORTH - SOUTH) / 10
                top = 1 - course[k] / 8
                chart = [(a, top - slope * 1.012 / 10), (b, top - slope * 1.012 / 10), (b, top), (a, top)]
                faces.append(face if sign > 0 else face[::-1])
                uvs.append(chart if sign > 0 else chart[::-1])
            self.skin("Pantiles", "Roof tile", points, faces, uvs)

    # Trim ------------------------------------------------------------------
    def sweep(self, group, finish, path, frames, profile, closed=False, scale=6.0):
        """Run a counterclockwise moulding section along a path of (point, right, up)."""
        points, faces, uvs = [], [], []
        n = len(profile)
        girth = [0.0]
        for a, b in zip(profile, (*profile[1:], profile[0])):
            girth.append(girth[-1] + float(np.hypot(b[0] - a[0], b[1] - a[1])))
        run = 0.0
        runs_ = []
        for k, (p, (right, up)) in enumerate(zip(path, frames)):
            if k:
                run += float(np.linalg.norm(np.subtract(p, path[k - 1])))
            runs_.append(run)
            points += [np.add(p, np.multiply(right, a) + np.multiply(up, b)) for a, b in profile]
        for k in range(len(path) - 1):
            for i in range(n):
                j = (i + 1) % n
                faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
                uvs.append([(runs_[k] / scale, girth[i] / scale), (runs_[k] / scale, girth[i + 1] / scale),
                            (runs_[k + 1] / scale, girth[i + 1] / scale), (runs_[k + 1] / scale, girth[i] / scale)])
        if not closed:
            last = n * (len(path) - 1)
            for cap in (tuple(range(n - 1, -1, -1)), tuple(range(last, last + n))):
                faces.append(cap)
                uvs.append([(profile[i % n][0] / scale, profile[i % n][1] / scale) for i in cap])
        # Orientation follows the path. Normalize against the centroid of the first ring.
        center = np.mean(points[:n], 0)
        a, b, c = (np.asarray(points[i]) for i in faces[0][:3])
        if np.dot(np.cross(b - a, c - a), a - center) < 0:
            faces = [f[::-1] for f in faces]
            uvs = [t[::-1] for t in uvs]
        self.skin(group, finish, points, faces, uvs)

    def box(self, group, finish, low, high):
        (x0, y0, z0), (x1, y1, z1) = low, high
        p = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        uvs = [[((p[i][0] + p[i][1]) / 6, (p[i][2] + p[i][1] * 0.3) / 6) for i in f] for f in faces]
        self.skin(group, finish, p, faces, uvs)

    def cornices(self):
        crown = ((0, -0.95), (0.16, -0.95), (0.2, -0.6), (0.44, -0.44), (0.5, -0.16), (0.5, 0.02), (0, 0.02))
        if not self.fine:
            crown = ((0, -0.95), (0.5, -0.3), (0.5, 0.02), (0, 0.02))
        for s in (-1, 1):
            frame = ((s, 0, 0), (0, 0, 1))
            self.sweep("Eaves", "Stucco", [(s * (OUT - 0.02), SOUTH, EAVES), (s * (OUT - 0.02), NORTH, EAVES)], [frame] * 2, crown)
        for y, s in ((SOUTH, -1), (NORTH, 1)):
            frame = ((0, s, 0), (0, 0, 1))
            self.sweep("Gable string", "Stucco", [(-OUT, y, EAVES), (OUT, y, EAVES)], [frame] * 2, crown)
            up = np.array([(RIDGE - EAVES), 0, OUT]) / np.hypot(OUT, RIDGE - EAVES)
            for m in (-1, 1):
                rake = ((0, s, 0), (m * up[0], 0, up[2]))
                self.sweep("Raking cornice", "Stucco", [(m * OUT, y, EAVES), (0, y, RIDGE)], [rake] * 2, crown)
        if self.fine:
            for s in (-1, 1):
                for i in range(108):
                    y = SOUTH + 0.8 + i * 1.2
                    a, b = sorted((s * (OUT - 0.02), s * (OUT + 0.3)))
                    self.box("Eaves", "Stucco", (a, y - 0.3, EAVES - 1.3), (b, y + 0.3, EAVES - 0.93))
            for y, s in ((SOUTH, -1), (NORTH, 1)):
                for i in range(41):
                    x = -24 + i * 1.2
                    a, b = sorted((y - s * 0.02, y + s * 0.3))
                    self.box("Gable string", "Stucco", (x - 0.3, a, EAVES - 1.3), (x + 0.3, b, EAVES - 0.93))
            ring = [(0.55 * cos(pi * k / 8), 0.42 * sin(pi * k / 8) - 0.05) for k in range(9)] + [(-0.55, -0.3), (0.55, -0.3)]
            self.sweep("Ridge", "Roof tile", [(0, SOUTH - 0.4, RIDGE), (0, NORTH + 0.4, RIDGE)],
                       [((1, 0, 0), (0, 0, 1))] * 2, ring, scale=10)

    def ledge(self):
        """Gilded cornice where the painted vault springs from the walls."""
        x, (a, b) = IN + 0.02, INNER
        corners = [(-x, a), (x, a), (x, b), (-x, b), (-x, a)]
        base = ((0, 0), (0.18, 0), (0.24, 0.16), (0.42, 0.24), (0.42, 0.34), (0, 0.34)) if self.fine else ((0, 0), (0.4, 0.2), (0.4, 0.34), (0, 0.34))
        bead = [(0.41 + 0.075 * cos(pi * k / 3), 0.29 + 0.075 * sin(pi * k / 3)) for k in range(6)] if self.fine else [(0.4, 0.22), (0.47, 0.29), (0.4, 0.36)]
        inward = ((0, 1), (-1, 0), (0, -1), (1, 0))
        for i in range(4):
            p, q = corners[i], corners[i + 1]
            n = (*inward[i], 0)
            for finish, section, lift in (("Stucco", base, 0), ("Gilt", bead, 0)):
                self.sweep("Springing cornice", finish, [(*p, SPRING - 0.06 + lift), (*q, SPRING - 0.06 + lift)],
                           [(n, (0, 0, 1))] * 2, section)

    def surrounds(self):
        if not self.fine:
            return
        for sign, wall in ((-1, WEST), (1, EAST)):
            for left, right in zip(wall, wall[1:]):
                curve = arch(left[-1], right[0])[1:-1]
                curve = [(curve[0][0], left[-1][1] + 0.6), *curve, (curve[-1][0], right[0][1] + 0.6)]
                mid = (curve[0][0] + curve[-1][0]) / 2
                path, frames = [], []
                for i, (y, z) in enumerate(curve):
                    a, b = curve[max(i - 1, 0)], curve[min(i + 1, len(curve) - 1)]
                    d = np.array([b[0] - a[0], b[1] - a[1]], float)
                    d /= np.linalg.norm(d)
                    n = np.array([-d[1], d[0]])
                    if np.dot(n, (y - mid, z - 5)) < 0:
                        n = -n
                    path.append((sign * (OUT - 0.02), y, z))
                    frames.append(((sign, 0, 0), (0, n[0], n[1])))
                section = ((0, 0.0), (0.24, 0.0), (0.24, 0.42), (0.36, 0.5), (0.36, 0.72), (0, 0.72))
                self.sweep("Window surround", "Stucco", path, frames, section)

    def turned(self, group, finish, rows, sides, y=FINIAL_Y, turn=0.5):
        points, faces, uvs = [], [], []
        run = 0.0
        heights = []
        for k, (z, r) in enumerate(rows):
            if k:
                run += float(np.hypot(z - rows[k - 1][0], r - rows[k - 1][1]))
            heights.append(run)
            points += [(r * cos(2 * pi * (i + turn) / sides), y + r * sin(2 * pi * (i + turn) / sides), z) for i in range(sides)]
        for k in range(len(rows) - 1):
            for i in range(sides):
                j = (i + 1) % sides
                faces.append((k * sides + i, k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i))
                a, b = i / sides * 1.5, (i + 1) / sides * 1.5
                uvs.append([(a, heights[k] / 6), (b, heights[k] / 6), (b, heights[k + 1] / 6), (a, heights[k + 1] / 6)])
        last = sides * (len(rows) - 1)
        for cap in (tuple(range(sides - 1, -1, -1)), tuple(range(last, last + sides))):
            faces.append(cap)
            uvs.append([((points[i][0]) / 6, (points[i][1] - y) / 6) for i in cap])
        self.skin(group, finish, points, faces, uvs)

    def finial(self):
        if self.fine:
            rows = [(20.9, 0.18), (21.4, 0.62), (22.4, 0.95), (23.5, 1.62), (23.7, 1.95), (24.1, 1.95), (24.2, 1.86), (28.4, 1.84), (28.5, 2.0), (28.8, 2.0), (28.95, 1.72), (31.1, 1.6), (31.2, 1.78),
                    (31.5, 1.82), (31.68, 1.6), (32.1, 1.02), (32.5, 0.88), (34.2, 0.76), (34.3, 0.92), (34.62, 0.92), (34.7, 0.6)]
        else:
            rows = [(21.2, 0.3), (24.1, 1.86), (31.6, 1.65), (32.4, 0.88), (34.6, 0.78)]
        self.turned("Finial", "Stucco", rows, 8 if not self.fine else 16)
        n = 20 if self.fine else 6
        k = 10 if self.fine else 3
        orb = [(35.35 - 0.86 * cos(pi * i / k), max(0.05, 0.86 * sin(pi * i / k))) for i in range(k + 1)]
        self.turned("Cross", "Gilt", orb, n)
        for low, high in (((-0.25, -0.25, 35.9), (0.25, 0.25, 51.6)), ((-4.75, -0.24, 47.72), (4.74, 0.24, 48.22))):
            self.box("Cross", "Gilt", np.add(low, (0, FINIAL_Y, 0)), np.add(high, (0, FINIAL_Y, 0)))
        if self.fine:
            for x, z in ((0, 51.52), (-4.67, 47.97), (4.66, 47.97)):
                ball = [(z - 0.34 * cos(pi * i / 6), max(0.02, 0.34 * sin(pi * i / 6))) for i in range(7)]
                points_before = len(self.skins)
                self.turned("Cross", "Gilt", ball, 10)
                group, finish, points, faces, uvs = self.skins.pop(points_before)
                self.skins.append((group, finish, points + ROLL @ np.array([x, 0, 0]), faces, uvs))
            self.turned("Cross", "Gilt", [(47.45, 0.12), (47.6, 0.42), (48.34, 0.42), (48.5, 0.12)], 12)

    def blocks(self):
        """Masonry shaken loose along the tear, still held by the mortar."""
        rng = np.random.default_rng(1508)
        for sign, wall in ((-1, WEST), (1, EAST)):
            for part in wall:
                a, b = part[0][0] + 0.8, part[-1][0] - 0.8
                for _ in range(int((b - a) / 1.5)):
                    y = rng.uniform(a, b)
                    x = sign * rng.uniform(IN + 0.7, OUT - 0.7)
                    self.stone(rng, x, y, lerp(part, y))
        for index, (y0, y1) in enumerate(((SOUTH, INNER[0]), (INNER[1], NORTH))):
            for _ in range(28):
                x, y = rng.uniform(-19.5, 19.5), rng.uniform(y0 + 0.7, y1 - 0.7)
                f = (y - y0) / (y1 - y0)
                o, i = (lerp_foot(x, GABLES[index][k], y, index) for k in (0, 1))
                self.stone(rng, x, y, o + (i - o) * (f if index == 0 else 1 - f))

    def stone(self, rng, x, y, z):
        size = rng.uniform((0.35, 0.45, 0.22), (0.8, 1.05, 0.46))
        q = np.array([[sx, sy, sz] for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) * size
        q += rng.uniform(-0.13, 0.13, (8, 3))
        yaw, tip = rng.uniform(0, pi), rng.normal(0, 0.28)
        rz = np.array([[cos(yaw), -sin(yaw), 0], [sin(yaw), cos(yaw), 0], [0, 0, 1]])
        rx = np.array([[1, 0, 0], [0, cos(tip), -sin(tip)], [0, sin(tip), cos(tip)]])
        q = q @ (rz @ rx).T + (x, y, self.torn(x, y, z) + 0.04)
        faces = [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        shift = rng.uniform(0, 1)
        d = rng.uniform(0.1, 0.62)
        uvs = [[(shift + a, 0.508 + 0.484 * (d + b)) for a, b in ((0, 0), (0.12, 0), (0.12, 0.2), (0, 0.2))] for _ in faces]
        self.skin("Loose masonry", "Masonry", q, faces, uvs)


def lerp_foot(x, path, y, index):
    """Gable tear height. Its corners take the height of the long walls they meet."""
    wall = WEST if x < 0 else EAST
    edge = lerp(wall[0] if index == 0 else wall[2], y)
    corner = [(-25, edge), (-20.75, edge)] + [p for p in path if abs(p[0]) < 20] + [(20.75, edge), (25, edge)]
    return lerp(corner, x)


def build(fine):
    block = Block(fine)
    block.vault()
    block.side_wall(-1, WEST)
    block.side_wall(1, EAST)
    block.gable(0)
    block.gable(1)
    block.roof()
    block.cornices()
    block.ledge()
    block.surrounds()
    block.finial()
    if fine:
        block.blocks()
    return block

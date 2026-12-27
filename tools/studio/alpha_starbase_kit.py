"""Surface-frame modelling kit for the starbase modules. Pure NumPy, no Blender.

Points use retail units: +X right, +Y up, +Z toward the viewer. Outlines run
counterclockwise seen from outside.
"""

from contextlib import contextmanager
from math import cos, floor, sin, tau

import numpy as np

# Map repeats per unit for the tiling finishes.
RATE = {"Hull": 1 / 420, "Works": 1 / 300, "Drive": 1 / 60, "Steel": 1 / 110}
SHEET = 1024
# Rows of the truss sheet: first and last pixel from the top, units along one repeat.
BANDS = {
    "side": (4, 108, 200),
    "top": (116, 208, 200),
    "under": (216, 344, 200),
    "duct": (352, 548, 400),
    "flank": (556, 752, 400),
    "steel": (760, 836, 200),
    "hazard": (844, 892, 60),
    "ribs": (900, 1020, 200),
}
# The lamp sheet has eight by eight cells. Its first four rows are runs of windows, two
# mostly lit and two mostly dark, which repeat sideways. Single lamps follow.
LAMPS = {"white": 32, "dock": 33, "green": 34, "amber": 35, "red": 36, "strip": 37}
# Smallest plate, in square units, that the far model keeps.
FAR_PLATE = 20000


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def turn(angles):
    """Module attitude: yaw, then pitch, then roll, in degrees."""
    a, b, c = np.radians(angles)
    yaw = np.array([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])
    pitch = np.array([[1, 0, 0], [0, cos(b), sin(b)], [0, -sin(b), cos(b)]])
    roll = np.array([[cos(c), -sin(c), 0], [sin(c), cos(c), 0], [0, 0, 1]])
    return yaw @ pitch @ roll


def area(poly):
    x, y = np.asarray([p[:2] for p in poly], float).T
    return float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) / 2


def upright(poly):
    """The same outline, counterclockwise."""
    poly = np.asarray(poly, float)
    return poly if area(poly) > 0 else poly[::-1]


def shrink(poly, d):
    """Offset a counterclockwise outline inward by d."""
    p = np.asarray(poly, float)
    e = np.roll(p, -1, 0) - p
    n = np.stack((-e[:, 1], e[:, 0]), 1) / np.linalg.norm(e, axis=1)[:, None]
    m = np.roll(n, 1, 0)
    return p + d * (m + n) / (1 + np.sum(m * n, 1))[:, None]


def quad4(x0, y0, x1, y1):
    return (x0, y0), (x1, y0), (x1, y1), (x0, y1)


def ngon(radius, count, phase=0.5):
    return [(radius * cos(tau * (i + phase) / count), radius * sin(tau * (i + phase) / count)) for i in range(count)]


def mirrored(poly):
    return [(-p[0], *p[1:]) for p in poly][::-1]


def newell(p):
    return sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(p) - 1))


def ears(points):
    """Triangles of a simple outline, cut in its best projection plane."""
    p = np.asarray(points, float)
    n = newell(p)
    k = int(np.argmax(np.abs(n)))
    q = np.delete(p, k, 1)
    if (n[k] > 0) == (k == 1):
        q = q * (-1, 1)
    ids, out = list(range(len(q))), []

    def cross(a, b, c):
        return (q[b][0] - q[a][0]) * (q[c][1] - q[a][1]) - (q[b][1] - q[a][1]) * (q[c][0] - q[a][0])

    while len(ids) > 3:
        for i in range(len(ids)):
            a, b, c = ids[i - 1], ids[i], ids[(i + 1) % len(ids)]
            if cross(a, b, c) <= 1e-7:
                continue
            others = [r for r in ids if r not in (a, b, c)]
            if any(min(cross(a, b, r), cross(b, c, r), cross(c, a, r)) >= -1e-9 for r in others):
                continue
            out.append((a, b, c))
            ids.pop(i)
            break
        else:
            raise ValueError("Outline crosses itself")
    return [*out, tuple(ids)]


class Shape:
    """Polygons grouped by finish. `at` opens a surface frame whose Z points outward."""

    def __init__(self, fine, detail=1.0):
        self.fine = fine
        # Share of small fittings to build. Modules used many times carry fewer.
        self.detail = detail
        self.skins = {}
        self.frame = np.eye(3), np.zeros(3)

    @contextmanager
    def at(self, origin=(0, 0, 0), right=(1, 0, 0), up=(0, 1, 0)):
        x = unit(right)
        z = unit(np.cross(x, up))
        m, o = saved = self.frame
        self.frame = m @ np.stack((x, np.cross(z, x), z), 1), m @ np.asarray(origin, float) + o
        yield self
        self.frame = saved

    # Faces -----------------------------------------------------------------
    def put(self, finish, points, uv=None):
        m, o = self.frame
        p = np.asarray(points, float) @ m.T + o
        if uv is None:
            uv = self.project(finish, p)
        cuts = [tuple(range(len(p)))] if len(p) < 5 else ears(p)
        base, faces, maps = self.skins.setdefault(finish, ([], [], []))
        for cut in cuts:
            q = p[list(cut)]
            if np.linalg.norm(newell(q)) < 0.02:
                continue
            start = len(base)
            base.extend(q)
            faces.append(tuple(range(start, start + len(q))))
            maps.append([tuple(map(float, uv[i])) for i in cut])

    def project(self, finish, p):
        if finish == "Signal":
            # Loose beacon faces all read the middle of the red cell.
            return np.tile((4.5 / 8, 3.5 / 8), (len(p), 1)) + p[:, :2] % 1 / 100
        n = newell(p)
        if np.linalg.norm(n) < 1e-9:
            return np.zeros((len(p), 2))
        n = unit(n)
        u = np.array([1.0, 0, 0]) if abs(n[1]) > 0.93 else unit(np.cross((0, 1, 0), n))
        v = np.cross(n, u)
        uv = np.stack((p @ u, p @ v), 1) * RATE.get(finish, 1 / 200)
        # Whole repeats carry no information and cost precision.
        return uv - np.floor(uv.min(0))

    def strip(self, name, a, b, c, d, shift=0.0):
        """Quad a-b-c-d with one band of the truss sheet running from a to b."""
        top, low, span = BANDS[name]
        run = np.linalg.norm(np.subtract(b, a)) / span
        v0, v1 = 1 - low / SHEET, 1 - top / SHEET
        self.put("Truss", (a, b, c, d), ((shift, v0), (shift + run, v0), (shift + run, v1), (shift, v1)))

    def glow(self, cell, poly, z=0.0, finish="Signal"):
        """Lamp or lit window. Its outline is stretched over one cell of the lamp sheet."""
        poly = upright(poly)
        low, size = poly[:, :2].min(0), np.ptp(poly[:, :2], 0)
        k = LAMPS.get(cell, cell)
        uv = (0.08 + 0.84 * (poly[:, :2] - low) / size + (k % 8, 7 - k // 8)) / 8
        height = poly[:, 2] if poly.shape[1] > 2 else np.full(len(poly), z)
        self.put(finish, np.column_stack((poly[:, :2], height)), uv)

    def quad(self, finish, q):
        """Split a warped quad, keep a flat one whole and collapse a repeated corner."""
        q = [np.asarray(p, float) for p in q]
        q = [p for i, p in enumerate(q) if np.linalg.norm(p - q[i - 1]) > 1e-4]
        if len(q) == 4:
            n = np.cross(q[1] - q[0], q[2] - q[0])
            if abs(n @ (q[3] - q[0])) > 0.02 * max(np.linalg.norm(n), 1e-9):
                self.put(finish, q[:3])
                self.put(finish, (q[0], q[2], q[3]))
                return
        if len(q) > 2:
            self.put(finish, q)

    # Solids ----------------------------------------------------------------
    def loft(self, finish, rings, caps=(True, True), bands=None):
        """Closed sections, turned to face outward. `bands` names a truss row for each side."""
        rings = [np.asarray(r, float) for r in rings]
        center = np.mean(np.concatenate(rings), 0)
        n = len(rings[0])
        volume = 0.0
        for r, s in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                for t in ((r[i], r[j], s[j]), (r[i], s[j], s[i])):
                    volume += np.dot(t[0] - center, np.cross(t[1] - center, t[2] - center))
        out = volume > 0
        for r, s in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                if bands:
                    self.strip(bands[i], *((r[j], s[j], s[i], r[i]) if out else (s[j], r[j], r[i], s[i])))
                else:
                    self.quad(finish, (r[i], r[j], s[j], s[i]) if out else (r[j], r[i], s[i], s[j]))
        if caps[0]:
            self.put(finish, rings[0][::-1] if out else rings[0])
        if caps[1]:
            self.put(finish, rings[-1] if out else rings[-1][::-1])

    def bar(self, finish, low, high, skip=""):
        """Axis aligned block. `skip` lists hidden sides such as '-z'."""
        (a, b, c), (d, e, f) = low, high
        sides = {
            "-x": ((a, b, c), (a, b, f), (a, e, f), (a, e, c)),
            "+x": ((d, b, f), (d, b, c), (d, e, c), (d, e, f)),
            "-y": ((a, b, c), (d, b, c), (d, b, f), (a, b, f)),
            "+y": ((a, e, f), (d, e, f), (d, e, c), (a, e, c)),
            "-z": ((d, b, c), (a, b, c), (a, e, c), (d, e, c)),
            "+z": ((a, b, f), (d, b, f), (d, e, f), (a, e, f)),
        }
        for name, points in sides.items():
            if name not in skip:
                self.put(finish, points)

    def pipe(self, finish, path, r, sides=6):
        """Round conduit through a polyline, mitred at the bends. Ends stay open."""
        path = np.asarray(path, float)
        n = min(sides, 6 if self.detail > 0.5 else 4) if self.fine else 3
        steps = [unit(b - a) for a, b in zip(path, path[1:])]
        side = unit(np.cross(steps[0], (0, 0, 1) if abs(steps[0][2]) < 0.9 else (0, 1, 0)))
        rings = []
        for i, p in enumerate(path):
            t0, t1 = steps[max(i - 1, 0)], steps[min(i, len(steps) - 1)]
            miter = unit(t0 + t1)
            side = side - np.dot(side, t1) / (1 + np.dot(t0, t1)) * (t0 + t1)
            up = np.cross(t1, side)
            around = [r * (cos(tau * k / n) * side + sin(tau * k / n) * up) for k in range(n)]
            rings.append([p + q - t1 * np.dot(q, miter) / np.dot(t1, miter) for q in around])
        self.loft(finish, rings, (False, False))

    # Surface work ----------------------------------------------------------
    def slab(self, finish, poly, h=3.0, side=None, z=0.0, bevel=None):
        """Raised plate with a chamfered edge. The far model keeps its color as a flat patch."""
        poly = upright(poly)
        if not self.fine:
            if area(poly) > FAR_PLATE:
                self.put(finish, np.column_stack((poly, np.full(len(poly), z + min(h, 2.0)))))
            return
        # A chamfer never eats more than most of a narrow strip.
        girth = np.linalg.norm(poly - np.roll(poly, -1, 0), axis=1).sum()
        inner = shrink(poly, min(h if bevel is None else bevel, 0.8 * area(poly) / girth))
        a = np.column_stack((poly, np.full(len(poly), z)))
        b = np.column_stack((inner, np.full(len(poly), z + h)))
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            self.put(side or finish, (a[i], a[j], b[j], b[i]))
        self.put(finish, b)

    def rim(self, finish, poly, width=3.0, h=2.0, bed=None, z=0.0):
        """Raised frame around a sunken bed. Returns the inner outline."""
        poly = upright(poly)
        inner = shrink(poly, width)
        n = len(poly)
        if self.fine:
            rows = [np.column_stack((q, np.full(n, k))) for q, k in ((poly, z), (poly, z + h), (inner, z + h), (inner, z))]
            for r, s in zip(rows, rows[1:]):
                for i in range(n):
                    j = (i + 1) % n
                    self.put(finish, (r[i], r[j], s[j], s[i]))
        if bed and (self.fine or area(inner) > FAR_PLATE):
            self.put(bed, np.column_stack((inner, np.full(n, z + (0.3 if self.fine else 1.2)))))
        return inner

    def block(self, finish, x, y, w, h, d, z=0.0, chamfer=0.4):
        """Small fitting. Left out of the far model."""
        if self.fine:
            self.slab(finish, quad4(x - w / 2, y - h / 2, x + w / 2, y + h / 2), d, z=z, bevel=chamfer)

    def spin(self, profile, count=16, x=0.0, y=0.0):
        """Lathe (finish, radius, height) rows about the frame's Z axis. Near model only."""
        if not self.fine:
            return
        count = max(6, round(count * max(self.detail, 0.4)))
        rings = [[(x + u, y + v, z) for u, v in ngon(r, count)] for _, r, z in profile]
        for (name, *_), a, b in zip(profile[1:], rings, rings[1:]):
            for i in range(count):
                j = (i + 1) % count
                self.put(name, (a[i], a[j], b[j], b[i]))
        self.put(profile[-1][0], rings[-1])

    def windows(self, box, cols, rows, lit, seed, tall=0.55, z=0.45, keep=None):
        """Rows of panes, one strip of the lamp sheet each. The far model keeps every fourth row."""
        x0, y0, x1, y1 = box
        rng = np.random.default_rng(seed)
        w, h = (x1 - x0) / cols, (y1 - y0) / rows
        for r in range(rows):
            y, start = y0 + h * (r + 0.5), int(rng.integers(0, 8))
            line = int(rng.random() > lit) * 2 + int(rng.integers(0, 2))
            on = [c for c in range(cols) if keep is None or keep(x0 + w * (c + 0.5), y)]
            if not on or not self.fine and (r % 4 or cols < 8):
                continue
            a, b = x0 + w * on[0], x0 + w * (on[-1] + 1)
            d, lift = h * tall / 2, z if self.fine else 2.4
            u0, u1 = start / 8, (start + on[-1] + 1 - on[0]) / 8
            v0, v1 = (7.08 - line) / 8, (7.92 - line) / 8
            strip = [(a, y - d, lift), (b, y - d, lift), (b, y + d, lift), (a, y + d, lift)]
            self.put("Signal", strip, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))

    def clutter(self, box, count, seed, tall=5.0, step=6.0, keep=None, z=0.0):
        """Service boxes, ducts and fins snapped to a grid so neighbours never collide."""
        if not self.fine:
            return
        x0, y0, x1, y1 = box
        count = round(count * self.detail)
        rng = np.random.default_rng(seed)
        cols, rows = max(1, floor((x1 - x0) / step)), max(1, floor((y1 - y0) / step))
        used = np.zeros((rows, cols), bool)
        for _ in range(count * 5):
            w, h = rng.choice((1, 1, 2, 3, 5), 2)
            c, r = rng.integers(0, cols), rng.integers(0, rows)
            height, finish = tall * rng.uniform(0.35, 1), rng.choice(("Works", "Works", "Steel", "Hull"))
            if c + w > cols or r + h > rows or used[r : r + h, c : c + w].any():
                continue
            low = np.array((x0 + c * step + 0.6, y0 + r * step + 0.6))
            high = low + np.array((w, h)) * step - 1.2
            if keep and not all(keep(x, y) for x in (low[0], high[0]) for y in (low[1], high[1])):
                continue
            used[r : r + h, c : c + w] = True
            self.slab(str(finish), quad4(*low, *high), height, z=z, bevel=0.35)
            count -= 1
            if count <= 0:
                break

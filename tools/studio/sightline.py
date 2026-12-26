"""Lay out a station set through its fixed camera.

The control rooms have to land on hit regions that the game owns. Shapes are
drawn in the 640 by 480 station layout and cast onto planes in metres, so each
panel keeps its place in the frame and still has real depth and thickness.
"""

from math import atan2, cos, pi, sin, tau

from .parts import Kit

FOCAL = 464.0
HORIZON = 206.0
EYE = 2.55


def point(u, v, depth):
    return (u - 320) * depth / FOCAL, depth, EYE + (HORIZON - v) * depth / FOCAL


def add(a, b, scale=1.0):
    return tuple(p + q * scale for p, q in zip(a, b))


def dot(a, b):
    return sum(p * q for p, q in zip(a, b))


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def unit(v):
    size = dot(v, v) ** 0.5
    return tuple(c / size for c in v)


def blend(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


class Plane:
    """A surface facing the camera. Lift moves a trace off it toward the room."""

    def __init__(self, origin, normal):
        normal = unit(normal)
        facing = dot(normal, add((0, 0, EYE), origin, -1))
        self.normal = normal if facing > 0 else tuple(-c for c in normal)
        self.origin = origin

    def at(self, u, v, lift=0.0):
        ray = ((u - 320) / FOCAL, 1.0, (HORIZON - v) / FOCAL)
        eye = (0, 0, EYE)
        base = add(self.origin, self.normal, lift)
        scale = dot(self.normal, add(base, eye, -1)) / dot(self.normal, ray)
        if scale <= 0:
            raise ValueError(f"({u}, {v}) looks past the surface")
        return add(eye, ray, scale)

    def shifted(self, lift):
        return Plane(add(self.origin, self.normal, lift), self.normal)


def through(a, b, c):
    """A plane from three (u, v, depth) sights."""
    a, b, c = (point(*p) for p in (a, b, c))
    return Plane(a, cross(add(b, a, -1), add(c, a, -1)))


def upright(a, b):
    """A vertical plane through two positions in metres."""
    return Plane(a, cross(add(b, a, -1), (0, 0, 1)))


def facing(depth):
    return Plane((0, depth, EYE), (0, -1, 0))


FLOOR = Plane((0, 0, 0), (0, 0, 1))


class Barrel:
    """The far inner side of a round room. Lift moves a trace toward its axis."""

    def __init__(self, center, radius):
        self.center = center
        self.radius = radius

    def spot(self, angle, z, lift=0.0):
        r = self.radius - lift
        return self.center[0] + r * cos(angle), self.center[1] + r * sin(angle), z

    def at(self, u, v, lift=0.0):
        x, y = self.center
        a = (u - 320) / FOCAL
        half, gap = a * x + y, x * x + y * y - (self.radius - lift) ** 2
        root = half * half - (a * a + 1) * gap
        if root < 0 or half + root**0.5 <= 0:
            raise ValueError(f"({u}, {v}) looks past the wall")
        return point(u, v, (half + root**0.5) / (a * a + 1))

    def azimuth(self, u, lift=0.0):
        """Bearing of a column in the frame, continuous except behind the camera."""
        x, y, _ = self.at(u, HORIZON, lift)
        return pi / 2 - atan2(x - self.center[0], y - self.center[1])


def curve(points, steps=6):
    """Pass a Catmull-Rom spline through every control point."""
    ends = [points[0], *points, points[-1]]
    result = []
    for i in range(len(points) - 1):
        a, b, c, d = ends[i : i + 4]
        for j in range(steps):
            t = j / steps
            result.append(
                tuple(
                    0.5
                    * (
                        2 * q
                        + (r - p) * t
                        + (2 * p - 5 * q + 4 * r - s) * t * t
                        + (3 * q - p - 3 * r + s) * t**3
                    )
                    for p, q, r, s in zip(a, b, c, d)
                )
            )
    return [*result, tuple(points[-1])]


def shrink(outline, amount):
    """Pull a layout polygon toward its center by a number of pixels."""
    x = sum(p[0] for p in outline) / len(outline)
    y = sum(p[1] for p in outline) / len(outline)
    result = []
    for u, v in outline:
        size = ((u - x) ** 2 + (v - y) ** 2) ** 0.5 or 1
        k = max(0.0, 1 - amount * 1.35 / size)
        result.append((x + (u - x) * k, y + (v - y) * k))
    return result


def inside(quad, s, t):
    """Bilinear position in a quad given clockwise from its top left corner."""
    return blend(blend(quad[0], quad[1], s), blend(quad[3], quad[2], s), t)


def patch(quad, s0, t0, s1, t1):
    return [inside(quad, s, t) for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]


def clip(outline, a, b, c):
    """Keep the part of a convex polygon with a*u + b*v >= c."""
    result = []
    for i, p in enumerate(outline):
        q = outline[(i + 1) % len(outline)]
        m, n = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if m >= 0:
            result.append(p)
        if (m < 0) != (n < 0):
            result.append(blend(p, q, m / (m - n)))
    return result


class Set(Kit):
    def __init__(self):
        super().__init__(True)

    def slab(self, finish, plane, outline, thick=0.05, bevel=0.0, lift=0.0):
        front = [plane.at(u, v, lift) for u, v in outline]
        back = [add(p, plane.normal, -thick) for p in front]
        self.loft(finish, [front, back], bevel)

    def frame(self, finish, plane, outer, inner, thick=0.05, bevel=0.0, lift=0.0):
        """A plate with one opening. Both outlines have the same number of corners."""
        out = [plane.at(u, v, lift) for u, v in outer]
        hole = [plane.at(u, v, lift) for u, v in inner]
        rings = [
            [a, b, add(b, plane.normal, -thick), add(a, plane.normal, -thick)] for a, b in zip(out, hole)
        ]
        self.loft(finish, rings, bevel, True)

    def skin(self, finish, left, right, thick, bevel=0.0):
        """A ribbon between two space curves, extruded by one thickness vector."""
        rings = [[a, b, add(b, thick), add(a, thick)] for a, b in zip(left, right)]
        self.loft(finish, rings, bevel)

    def wrap(self, finish, barrel, top, low, thick=0.1, bevel=0.0, lift=0.0):
        """Bend a panel around a round wall between two traced edges."""
        back = lift - thick
        rings = [
            [barrel.at(*a, lift), barrel.at(*b, lift), barrel.at(*b, back), barrel.at(*a, back)]
            for a, b in zip(top, low)
        ]
        self.loft(finish, rings, bevel)

    def arc(self, finish, center, section, start, end, count=48, bevel=0.0):
        """Turn a closed (radius, height) section about a vertical axis."""
        x, y = center
        loop = abs(end - start) > tau - 1e-6
        angles = [start + (end - start) * i / count for i in range(count if loop else count + 1)]
        self.loft(
            finish, [[(x + r * cos(a), y + r * sin(a), z) for r, z in section] for a in angles], bevel, loop
        )

    def tube(self, finish, path, radius, count=12, ribs=0.0):
        """Hose, rail or vessel. Give one radius, or one for each point of the path.

        Ribs is the depth of a corrugation at alternate sections.
        """
        rings = []
        for i, p in enumerate(path):
            along = unit(add(path[min(i + 1, len(path) - 1)], path[max(i - 1, 0)], -1))
            hint = (0, 1, 0) if abs(along[1]) < 0.94 else (1, 0, 0)
            a = unit(cross(along, hint))
            b = cross(along, a)
            r = (radius[i] if isinstance(radius, (list, tuple)) else radius) * (1 - ribs * (i % 2))
            rings.append(
                [add(add(p, a, r * cos(tau * j / count)), b, r * sin(tau * j / count)) for j in range(count)]
            )
        self.loft(finish, rings)

    def ball(self, finish, center, radius, count=28):
        half = count // 2
        self.loft(
            finish,
            [
                [
                    add(
                        center,
                        (
                            radius * sin(pi * i / half) * cos(tau * j / count),
                            radius * sin(pi * i / half) * sin(tau * j / count),
                            radius * cos(pi * i / half),
                        ),
                    )
                    for j in range(count)
                ]
                for i in range(1, half)
            ],
        )

    def stripes(self, finish, plane, outline, pitch, duty=0.5, slant=(1.0, 0.6), lift=0.004, start=0.0):
        """Painted warning bars across a convex outline, in layout pixels."""
        a, b = slant
        spans = [a * u + b * v for u, v in outline]
        edge = min(spans) + start * pitch
        while edge < max(spans):
            bar = clip(clip(outline, a, b, edge), -a, -b, -(edge + pitch * duty))
            if len(bar) > 2:
                self.slab(finish, plane, bar, 0.002, 0, lift)
            edge += pitch

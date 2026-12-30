"""Shared construction for the GalSpan hulls: draped armour, fittings and weathering.

Plans are laid out in units of 7.5 cm. X is the half-breadth, Y runs aft from the forward datum
and heights are already in metres. A Surface maps two coordinates to a point in studio metres,
where the bow is -Y. Panels, slots and seams are closed solids draped over those surfaces, so
the same measured outline can sit on a flat plate or on a dome.
"""

from math import cos, dist, pi, sin, sqrt, tau
from random import Random

from .parts import Kit
from .sable import cells, cross, minus, mix, unit
from .wings import trace

UNIT = 0.075
MIDDLE = 118.5  # Layout station placed at the studio origin.


def across(x):
    return x * UNIT


def along(y):
    return (y - MIDDLE) * UNIT


def curve(table, at):
    """Interpolate rows keyed by their first value without overshooting any of them."""
    if at <= table[0][0]:
        return tuple(table[0][1:])
    if at >= table[-1][0]:
        return tuple(table[-1][1:])
    i = next(i for i in range(len(table) - 1) if at <= table[i + 1][0])
    h = table[i + 1][0] - table[i][0]
    t = (at - table[i][0]) / h

    def pitch(j, c):
        return (table[j + 1][c] - table[j][c]) / (table[j + 1][0] - table[j][0])

    def tangent(j, c):
        if j == 0 or j == len(table) - 1:
            return pitch(min(j, len(table) - 2), c)
        a, b = pitch(j - 1, c), pitch(j, c)
        return 0.0 if a * b <= 0 else 2 * a * b / (a + b)

    return tuple(
        (2 * t**3 - 3 * t * t + 1) * table[i][c]
        + (t**3 - 2 * t * t + t) * h * tangent(i, c)
        + (3 * t * t - 2 * t**3) * table[i + 1][c]
        + (t**3 - t * t) * h * tangent(i + 1, c)
        for c in range(1, len(table[0]))
    )


class Surface:
    """A mapped skin. The hint tells which side of a point is outside."""

    def __init__(self, place, hint=(0, 0, 1)):
        self.place = place
        self.hint = hint if callable(hint) else lambda p: hint

    def flip(self, s):
        if s > 0:
            return self

        def place(u, v):
            x, y, z = self.place(u, v)
            return -x, y, z

        def hint(p):
            x, y, z = self.hint((-p[0], p[1], p[2]))
            return -x, y, z

        return Surface(place, hint)

    def outward(self, normal, p):
        side = sum(a * b for a, b in zip(normal, self.hint(p)))
        return normal if side >= 0 else tuple(-a for a in normal)

    def frame(self, u, v, step=0.05):
        """Origin, breadthwise axis, aft axis and outward normal at one spot."""
        p = self.place(u, v)
        a = minus(self.place(u + step, v), self.place(u - step, v))
        b = minus(self.place(u, v + step), self.place(u, v - step))
        n = self.outward(unit(cross(a, b)), p)
        # A wall square to the keel line has no aft direction. Run its fittings upward instead.
        k = 1 if abs(n[1]) < 0.999 else 2
        aft = unit(tuple((1.0 if i == k else 0.0) - n[k] * n[i] for i in range(3)))
        return p, cross(aft, n), aft, n


def plan(height):
    """A skin given by its height above the plan, addressed in layout units."""
    return Surface(lambda x, y: (across(x), along(y), height(x, y)))


def grid(region, columns, rows, box=(0, 0, 1, 1)):
    """Sample a region, itself a map from the unit square to surface coordinates."""
    a, b, c, d = box
    return [
        [region(a + (c - a) * i / columns, b + (d - b) * j / rows) for i in range(columns + 1)]
        for j in range(rows + 1)
    ]


def strip(low, high, left, right):
    """The region between two station limits and two edges, each a number or a (y, x) table."""

    def edge(side, y):
        return trace(side, y)[0] if isinstance(side, (list, tuple)) else side

    def region(s, t):
        y = low + (high - low) * t
        a, b = edge(left, y), edge(right, y)
        return a + (b - a) * s, y

    return region


class Spar:
    """A chamfered box beam. Rows give y, inner x, outer x, bottom, top and chamfer in metres."""

    def __init__(self, table):
        self.table = table

    def ring(self, y):
        a, b, low, high, cut = trace(self.table, y)
        a, b = across(a), across(b)
        c = min(cut, 0.42 * (b - a), 0.42 * (high - low))
        y = along(y)
        return [
            (x, y, z)
            for x, z in (
                (a + c, high),
                (b - c, high),
                (b, high - c),
                (b, low + c),
                (b - c, low),
                (a + c, low),
                (a, low + c),
                (a, high - c),
            )
        ]

    def facet(self, i):
        """0 is the top, then clockwise from the bow through the outer side and the bottom."""

        def place(t, y):
            ring = self.ring(y)
            return mix(ring[i], ring[(i + 1) % 8], t)

        angle = pi / 2 - i * pi / 4
        return Surface(place, (cos(angle), 0, sin(angle)))


class Hull:
    """A smooth fuselage with a crowned deck, a side band and a flat keel.

    Rows give y, half-breadth, deck, chine, lower edge of the band, half-breadth and height of the
    keel. Breadths are in layout units and heights in metres.
    """

    def __init__(self, table, crown=0.5):
        self.table = table
        self.crown = crown
        self.deck = plan(self.over)

    def row(self, y):
        return curve(self.table, y)

    def over(self, x, y):
        w, deck, chine, *_ = self.row(y)
        return chine + (deck - chine) * max(0.0, 1 - (x / w) ** 2) ** self.crown

    def _ruled(self, pick, hint):
        def place(t, y):
            (a, low), (b, high) = pick(self.row(y))
            return across(a + (b - a) * t), along(y), low + (high - low) * t

        return Surface(place, hint)

    @property
    def band(self):
        return self._ruled(lambda r: ((r[0], r[2]), (r[0] * 0.985, r[3])), (1, 0, 0))

    @property
    def cheek(self):
        return self._ruled(lambda r: ((r[0] * 0.985, r[3]), (r[4], r[5])), (1, 0, -0.6))

    @property
    def keel(self):
        return self._ruled(lambda r: ((-r[4], r[5]), (r[4], r[5])), (0, 0, -1))


class Vane:
    """A thin lifting surface addressed by chord fraction and breadth.

    Rows give x, leading station, trailing station, middle height and half thickness. Breadths and
    stations are in layout units, heights in metres.
    """

    def __init__(self, table):
        self.table = table
        self.top = Surface(lambda t, x: self.skin(t, x, 1), (0, 0, 1))
        self.under = Surface(lambda t, x: self.skin(t, x, -1), (0, 0, -1))

    def skin(self, t, x, side, shrink=0.0):
        lead, tail, z, thick = trace(self.table, x)
        full = max(0.14, max(0.0, sin(pi * min(1.0, max(0.0, t)) ** 0.72)) ** 0.7)
        return across(x), along(lead + (tail - lead) * t), z + side * (thick * full - shrink)

    def at(self, x, y):
        """Chord fraction of a station."""
        lead, tail, *_ = trace(self.table, x)
        return (y - lead) / (tail - lead)

    def ring(self, x, count, shrink):
        ticks = [i / count for i in range(count + 1)]
        upper = [self.skin(t, x, 1, shrink) for t in ticks]
        return upper + [self.skin(t, x, -1, shrink) for t in reversed(ticks)]


class Yard(Kit):
    """Drape closed panels over surfaces. Lifts, depths and bevels are in metres."""

    def slab(self, finish, top, bottom, bevel=0, waist=None):
        """Close two equal grids of points. An optional waist cuts a chamfer round the top."""
        n, m = len(top[0]), len(top)
        layers = [bottom, *([waist] if waist else []), top]
        points = [p for layer in layers for row in layer for p in row]
        size = n * m
        crown = size * (len(layers) - 1)
        faces = []
        for j in range(m - 1):
            for i in range(n - 1):
                quad = (j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
                faces.append(tuple(crown + q for q in quad))
                faces.append(quad[::-1])
        rim = [*range(n), *(j * n + n - 1 for j in range(1, m))]
        rim += [*range(m * n - 2, (m - 1) * n - 1, -1), *(j * n for j in range(m - 2, 0, -1))]
        for k in range(len(layers) - 1):
            for a, b in zip(rim, rim[1:] + rim[:1]):
                faces.append((k * size + a, k * size + b, (k + 1) * size + b, (k + 1) * size + a))
        # A waist only uses its rim. Drop the unused interior points.
        used = sorted({i for face in faces for i in face})
        place = {old: new for new, old in enumerate(used)}
        self.raw(finish, [points[i] for i in used], [tuple(place[i] for i in f) for f in faces], bevel)

    def sheet(self, finish, surface, rows, lift=0.03, depth=0.05, edge=0.0, gap=0.0):
        """One plate over rows of surface coordinates, with optional open joints and chamfer."""
        points = [[surface.place(*uv) for uv in row] for row in rows]
        n, m = len(points[0]), len(points)

        def pull(table, amount):
            """Move the rim inward along the surface."""
            table = [list(row) for row in table]
            for row in table:
                for i, j in ((0, 1), (-1, -2)):
                    span = dist(row[i], row[j])
                    row[i] = mix(row[i], row[j], min(0.3, amount / span if span else 0))
            for i in range(n):
                for j, k in ((0, 1), (-1, -2)):
                    span = dist(table[j][i], table[k][i])
                    table[j][i] = mix(table[j][i], table[k][i], min(0.3, amount / span if span else 0))
            return table

        # Distant neighbours keep a hairline apart, so no two plates share an end face.
        joint = gap if self.fine else 0.004
        if joint:
            points = pull(points, joint / 2)
        normals = []
        for j in range(m):
            line = []
            for i in range(n):
                a = minus(points[j][min(i + 1, n - 1)], points[j][max(i - 1, 0)])
                b = minus(points[min(j + 1, m - 1)][i], points[max(j - 1, 0)][i])
                line.append(surface.outward(unit(cross(a, b)), points[j][i]))
            normals.append(line)

        def raised(table, amount):
            return [
                [
                    tuple(c + d * (amount(*uv) if callable(amount) else amount) for c, d in zip(p, normal))
                    for p, normal, uv in zip(row, line, spots)
                ]
                for row, line, spots in zip(table, normals, rows)
            ]

        def level(offset):
            return (lambda u, v: lift(u, v) + offset) if callable(lift) else lift + offset

        bottom = raised(points, level(-depth))
        if edge and self.fine:
            self.slab(
                finish,
                raised(pull(points, edge), level(0)),
                bottom,
                waist=raised(points, level(-edge * 0.8)),
            )
        else:
            self.slab(finish, raised(points, level(0)), bottom)

    def drape(self, finish, surface, region, lift=0.03, grain=0.36, coarse=(1, 4), **options):
        """One sheet over a whole region, with a density suited to the level."""
        columns, rows = density(surface, region, grain) if self.fine else coarse
        self.sheet(finish, surface, grid(region, columns, rows), lift, **options)

    def plating(
        self,
        finish,
        surface,
        region,
        key,
        size=1.3,
        lift=0.03,
        grain=0.36,
        busy=0.35,
        bolts=True,
        coarse=(1, 4),
        cuts=None,
        depth=0.05,
    ):
        """Armour a region with irregular plates. The dark frame shows through the joints."""
        if not self.fine:
            self.sheet(finish, surface, grid(region, *coarse), lift, depth)
            return
        rng = Random(key)
        lengths = measure(surface, region)
        for box in cuts or cells(rng, (0, 0, 1, 1), lengths, size):
            top = lift + rng.choice((-0.004, 0.0, 0.0, 0.005))

            def part(s, t, box=box):
                a, b, c, d = box
                return region(a + (c - a) * s, b + (d - b) * t)

            columns, rows = density(surface, part, grain)
            self.sheet(finish, surface, grid(part, columns, rows), top, depth, 0.008, 0.018)
            w, h = measure(surface, part)
            if min(w, h) < 0.32:
                continue
            if bolts:
                du, dv = 0.075 / w, 0.075 / h
                for s in (du, 1 - du):
                    for t in (dv, 1 - dv):
                        self.bolt(surface, *part(s, t), top)
            if min(w, h) > 0.42 and rng.random() < busy:
                self.fitting(rng, finish, surface, part, (w, h), top)

    def fitting(self, rng, finish, surface, part, extent, lift):
        """A small hatch, a grille or a row of flush slots."""
        frame = surface.frame(*part(rng.uniform(0.4, 0.6), rng.uniform(0.35, 0.65)))
        w = min(0.40, 0.5 * extent[0])
        h = min(0.30, 0.42 * extent[1])
        kind = rng.randrange(3)
        if kind == 0:
            self.pad("Ink", frame, box2(w, h), lift - 0.02, lift + 0.003)
            self.pad(finish, frame, box2(w - 0.03, h - 0.03), lift - 0.02, lift + 0.010, 0.004)
            self.pad("Ink", frame, box2(w * 0.3, 0.02), lift, lift + 0.012)
        elif kind == 1:
            self.pad("Ink", frame, box2(w, h), lift - 0.02, lift + 0.003)
            n = max(3, round(h / 0.055))
            for i in range(n):
                y = h * ((i + 0.5) / n - 0.5)
                self.pad("Titanium", frame, box2(w - 0.04, 0.024, 0, y), lift - 0.01, lift + 0.010)
        else:
            for i in range(3):
                spot = box2(0.026, h * 0.62, (i - 1) * 0.06)
                self.pad("Ink", frame, spot, lift - 0.02, lift + 0.004)

    def pad(self, finish, frame, outline, low, high, chamfer=0.0):
        """A flat fitting in the tangent plane. The outline is in metres, breadth then aft."""
        p, a, b, n = frame

        def ring(points, h):
            return [tuple(p[i] + a[i] * u + b[i] * v + n[i] * h for i in range(3)) for u, v in points]

        rings = [ring(outline, low), ring(outline, high)]
        if chamfer and self.fine:
            cx = sum(u for u, _ in outline) / len(outline)
            cy = sum(v for _, v in outline) / len(outline)
            reach = min(sqrt((u - cx) ** 2 + (v - cy) ** 2) for u, v in outline)
            t = min(0.35, chamfer * 1.4 / reach)
            rings[1] = ring(outline, high - chamfer)
            rings.append(ring([(u + (cx - u) * t, v + (cy - v) * t) for u, v in outline], high))
        self.loft(finish, rings)

    def turned(self, finish, frame, profile, count=32, loop=False, start=0.0, sweep=1.0):
        """Turn (height, radius) pairs about the normal. A partial sweep makes an arc."""
        p, a, b, n = frame
        whole = sweep >= 1
        count = count if self.fine else max(6, count // 4)

        def spot(angle, h, r):
            u, v = r * cos(angle), r * sin(angle)
            return tuple(p[i] + a[i] * u + b[i] * v + n[i] * h for i in range(3))

        if whole:
            angles = [tau * (i + 0.5) / count for i in range(count)]
            self.loft(finish, [[spot(q, h, r) for q in angles] for h, r in profile], 0, loop)
        else:
            count = max(3, round(count * sweep))
            angles = [tau * (start + sweep * i / count) for i in range(count + 1)]
            self.loft(finish, [[spot(q, h, r) for h, r in profile] for q in angles])

    def bolt(self, surface, u, v, lift):
        if not self.fine:
            return
        frame = surface.frame(u, v)
        self.pad("Ink", frame, circle(0.021, 6), lift - 0.004, lift + 0.003)
        self.pad("Titanium", frame, circle(0.013, 6), lift, lift + 0.009)

    def slot(self, surface, a, b, width, finish="Pearl", shape="dagger", lift=0.03, rim=0.022):
        """A bright pointed louver in a dark slot. Width and rim are in metres."""
        length = dist(a, b)
        side = (-(b[1] - a[1]) / length, (b[0] - a[0]) / length)
        steps = 8 if self.fine else 2
        profiles = {
            "dagger": lambda t: 0.10 + 0.90 * t,
            "lens": lambda t: 0.12 + 0.88 * sin(pi * t) ** 0.8,
            "bar": lambda t: 1.0,
        }

        def rows(grow):
            out = []
            for j in range(steps + 1):
                t = j / steps
                reach = (length * t - grow * (1 - 2 * t)) / length
                w = width / UNIT / 2 * profiles[shape](t) + grow
                x, y = a[0] + (b[0] - a[0]) * reach, a[1] + (b[1] - a[1]) * reach
                out.append([(x + side[0] * w, y + side[1] * w), (x - side[0] * w, y - side[1] * w)])
            return out

        self.sheet("Ink", surface, rows(rim / UNIT), lift, 0.05)
        self.sheet(finish, surface, rows(0), lift + 0.014, 0.05, 0.006)

    def seam(self, surface, points, width=0.022, lift=0.034, finish="Ink"):
        """A dark joint or a thin line of paint through a run of spots."""
        if not self.fine:
            return
        for a, b in zip(points, points[1:]):
            length = dist(a, b)
            u, v = -(b[1] - a[1]) / length, (b[0] - a[0]) / length
            w = width / UNIT / 2
            n = max(1, round(length * UNIT / 0.3))
            rows = []
            for j in range(n + 1):
                x, y = a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n
                rows.append([(x + u * w, y + v * w), (x - u * w, y - v * w)])
            self.sheet(finish, surface, rows, lift, 0.03)

    def scuffs(self, surface, region, count, key, finish="Titanium", lift=0.032, long=0.12):
        """Fine scratches dragged aft. The key keeps every rebuild identical."""
        if not self.fine:
            return
        rng = Random(key)
        for _ in range(count):
            frame = surface.frame(*region(rng.uniform(0.04, 0.96), rng.uniform(0.04, 0.96)))
            length = 0.03 + rng.random() ** 2 * long
            width = 0.001 + rng.random() ** 2 * 0.003
            lean = rng.uniform(-0.3, 0.3) * length
            shape = [(0, 0), (width, length * 0.3), (lean, length), (-width, length * 0.4)]
            self.pad(finish, frame, shape, lift - 0.02, lift + 0.0015)

    def hatch(self, surface, u, v, lift, radius=0.36, finish="Lagoon"):
        """The round access cover between two dark latch arcs."""
        frame = surface.frame(u, v)
        self.turned("Ink", frame, [(lift - 0.05, radius * 1.1), (lift + 0.004, radius * 1.1)], 40)
        self.turned(
            finish,
            frame,
            [(lift - 0.05, radius), (lift + 0.020, radius), (lift + 0.030, radius * 0.95)],
            40,
        )
        for start in (0.09, 0.59):
            ring = [(lift - 0.03, 1.17), (lift - 0.03, 1.5), (lift + 0.022, 1.5), (lift + 0.022, 1.17)]
            self.turned("Ink", frame, [(h, r * radius) for h, r in ring], 44, start=start, sweep=0.32)
            if self.fine:
                for i in range(5):
                    q = tau * (start + 0.04 + 0.06 * i)
                    c, d = cos(q) * radius * 1.335, sin(q) * radius * 1.335
                    e, f = cos(q), sin(q)
                    shape = [
                        (c + e * r - f * w, d + f * r + e * w)
                        for r, w in box2(radius * 0.17, radius * 0.07)
                    ]
                    self.pad("Titanium", frame, shape, lift, lift + 0.030)
        if self.fine:
            groove = [
                (h, r * radius) for h, r in ((0.02, 0.70), (0.034, 0.70), (0.034, 0.75), (0.02, 0.75))
            ]
            self.turned("Ink", frame, [(lift + h, r) for h, r in groove], 40, True)
            self.pad("Ink", frame, box2(radius * 1.1, 0.022), lift, lift + 0.034)
            for i in range(8):
                q = tau * i / 8
                spot = [
                    (x + 0.85 * radius * cos(q), y + 0.85 * radius * sin(q)) for x, y in circle(0.015, 6)
                ]
                self.pad("Titanium", frame, spot, lift, lift + 0.037)

    def spar(self, finish, beam, s=1, frame="Ink", *, plating=0.0):
        """The solid core of a beam. Distant levels paint the core and carry no plates."""
        if plating and not self.fine:
            # Include the missing cladding in the distant core.
            dx = plating / UNIT
            beam = Spar([(y, a - dx, b + dx, lo - plating, hi + plating, c + 0.5 * plating)
                         for y, a, b, lo, hi, c in beam.table])
        rows = [beam.ring(row[0]) for row in beam.table]
        self.loft(frame if self.fine else finish, [[(s * x, y, z) for x, y, z in r] for r in rows])

    def vane(self, finish, wing, s=1, frame="Ink", *, plating=0.0):
        """The solid core of a lifting surface. Distant levels paint it and carry no plates."""
        spots = [row[0] for row in wing.table]
        count, shrink = (12, 0.008) if self.fine else (4, -plating)
        rings = [[(s * x, y, z) for x, y, z in wing.ring(spot, count, shrink)] for spot in spots]
        self.loft(frame if self.fine else finish, rings)

    def edging(self, finish, points, out, width, height):
        """A wedge bead along an edge, in metres. Out is a plan vector on its open side."""
        rings = []
        for i, (x, y, z) in enumerate(points):
            a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
            u, v = b[1] - a[1], a[0] - b[0]
            size = sqrt(u * u + v * v)
            if u * out[0] + v * out[1] < 0:
                size = -size
            u, v = u / size, v / size
            back = 0.8 * width
            rings.append(
                [
                    (x + u * width, y + v * width, z),
                    (x - u * back, y - v * back, z + height),
                    (x - u * back, y - v * back, z - height),
                ]
            )
        self.loft(finish, rings)

    def clad(self, finish, beam, s, y0, y1, key, facets=range(8), size=1.3, busy=0.2, lift=0.02):
        """Plate the sides of a beam between two stations."""
        if not self.fine:
            return
        inside = [row[0] for row in beam.table if y0 < row[0] < y1]
        for a, b in zip([y0, *inside], [*inside, y1]):
            for i in facets:
                face = beam.facet(i).flip(s)
                wide = measure(face, strip(a, b, 0.0, 1.0))[0]
                if wide < 0.03:
                    continue
                self.plating(
                    finish,
                    face,
                    strip(a, b, 0.0, 1.0),
                    f"{key} {i} {a}",
                    size,
                    lift,
                    grain=9,
                    busy=busy if i in (0, 2, 6) else 0,
                    bolts=wide > 0.3,
                    depth=0.03,
                )

    def body(self, hull, stations, opening=None, sink=0.8, *, far_segments=8):
        """The dark core of a fuselage, hollowed under a canopy given as (y, half-breadth)."""
        n = 18 if self.fine else far_segments
        rings = []
        for y in stations:
            w, deck, chine, skirt, bw, bottom = hull.row(y)
            ring = []
            for i in range(n + 1):
                x = -w * cos(pi * i / n)
                z = hull.over(x, y)
                if opening and self.fine and opening[0][0] < y < opening[-1][0]:
                    if abs(x) < trace(opening, y)[0]:
                        z -= (z - chine) * sink
                ring.append((across(x), along(y), z - 0.012))
            for x, z in ((w * 0.97, skirt), (bw, bottom + 0.01), (-bw, bottom + 0.01), (-w * 0.97, skirt)):
                ring.append((across(x), along(y), z))
            rings.append(ring)
        self.loft("Ink", rings)

    def crew(self, x, y, z, scale=1.0):
        """Seat, pilot and instrument light under the glass. Position is the eye point."""
        if not self.fine:
            return
        q = scale

        def spot(dx, dy, dz):
            return x + dx * q, y + dy * q, z + dz * q

        self.box("Ink", spot(0, 0.24, -0.16), (0.42 * q, 0.10 * q, 0.62 * q), 0.012)
        self.box("Titanium", spot(0, 0.20, 0.06), (0.24 * q, 0.10 * q, 0.16 * q), 0.012)
        self.box("Titanium", spot(0, 0.06, -0.36), (0.38 * q, 0.24 * q, 0.34 * q), 0.03)
        profile = [(-0.13, 0.05), (-0.09, 0.105), (0, 0.13), (0.08, 0.105), (0.125, 0.045)]
        self.lathe("Pearl", spot(0, 0.04, 0), "z", [(d * q, r * q) for d, r in profile], 24, 0, False)
        self.box("Ink", spot(0, -0.075, 0.005), (0.17 * q, 0.07 * q, 0.09 * q), 0.01)
        self.box("Ink", spot(0, -0.52, -0.24), (0.52 * q, 0.20 * q, 0.20 * q), 0.02)
        for i in (-1, 0, 1):
            self.box("Drive", spot(i * 0.15, -0.415, -0.21), (0.11 * q, 0.012, 0.07 * q))

    def bell(self, x, z, radius, end, long=1.3, count=44, *, idle=False):
        """A recessed exhaust: ribbed petals, a dark throat and an optional glowing deck."""
        n, r = count if self.fine else (18 if idle else 36), radius
        p = (x, along(end), z)
        self.lathe(
            "Titanium",
            p,
            "y",
            [
                (-long, r * 1.02),
                (-0.62 * r, r * 1.10),
                (-0.05, r * 1.0),
                (0, r * 0.96),
                (0, r * 0.88),
                (-0.75 * r, r * 0.92),
                (-long, r * 0.80),
            ],
            n,
        )
        deep = min(long - 0.05, 0.80 * r)
        self.lathe(
            "Ink", p, "y", [(-0.04, r * 0.90), (-0.04, r * 0.85), (-deep, r * 0.72), (-deep, r * 0.95)], n
        )
        # A recessed dish behind the liner. Idle engines leave emission to flight effects.
        dish = [(-deep - 0.03, r * 0.80), (-0.46 * deep, r * 0.80), (-0.52 * deep, r * 0.76)]
        if idle and not self.fine:
            # The liner hides the rim at distance. Only close the back of the throat.
            self.drum("Ink", (x, p[1] - deep, z), r * 0.80, 0.03, "y", 0, n)
        else:
            self.lathe("Ink" if idle else "Signal", p, "y", [*dish, (-deep, r * 0.62)], n, 0, False)
        if not self.fine:
            return
        self.ring("Titanium", (x, p[1] - deep * 0.82, z), r * 0.66, r * 0.60, 0.05, "y", 0, n)
        spike = [(-0.01, r * 0.20), (0.26 * r, r * 0.04)]
        self.lathe("Ink", (x, p[1] - deep, z), "y", spike, 20, 0, False)
        for d in (-0.60, -1.10):
            if -d * r < long:
                self.ring("Ink", (x, p[1] + d * r, z), r * 1.135, r, 0.035, "y", 0, n)
        petals = 18
        for i in range(petals):
            q = tau * (i + 0.5) / petals
            c, d = cos(q), sin(q)
            self.beam(
                "Ink",
                (x + r * 1.095 * c, p[1] - 0.56 * r, z + r * 1.095 * d),
                (x + r * 1.0 * c, p[1] - 0.05, z + r * 1.0 * d),
                0.02,
                0.02,
            )
            self.beam(
                "Titanium",
                (x + r * 0.84 * c, p[1] - 0.10, z + r * 0.84 * d),
                (x + r * 0.76 * c, p[1] - deep * 0.55, z + r * 0.76 * d),
                0.036,
                0.022,
            )

    def cannon(self, x, z, root, muzzle, radius=0.034):
        """A slim barrel with a sleeve and a bored muzzle. Stations are in layout units."""
        a, b = along(root), along(muzzle)
        self.drum("Ink", (x, (a + b) / 2, z), radius, a - b, "y", 0, 14)
        self.ring("Titanium", (x, b + 0.09, z), radius * 1.5, radius * 0.75, 0.18, "y", 0, 14)
        self.lathe(
            "Titanium",
            (x, a, z),
            "y",
            [(-0.34, radius * 1.45), (-0.05, radius * 2.0), (0.10, radius * 2.0)],
            14,
            0,
            False,
        )
        if self.fine:
            for i in range(5):
                self.ring(
                    "Titanium", (x, a - 0.44 - 0.075 * i, z), radius * 1.4, radius * 0.9, 0.034, "y", 0, 14
                )

    def scoop(self, s, lip, mouth, tail, low, high):
        """An open wedge intake. Lip, mouth and tail each give y, inner x and outer x."""

        def corner(row, side, z):
            return s * across(row[1 + side]), along(row[0]), z

        def quad(row, a, b):
            return [corner(row, 0, a), corner(row, 1, a), corner(row, 1, b), corner(row, 0, b)]

        skin = 0.05
        self.loft(
            "Ceramic", [quad(lip, low + 0.03, low + 0.07), quad(mouth, low - 0.02, low + skin)], 0.008
        )
        # Side walls rise from the lip to the brow.
        brow = (mouth[0] - 3.5, mouth[1], mouth[2])
        for side, turn in ((0, 1), (1, -1)):
            walls = []
            for d in (0.0, skin * turn):
                outline = [
                    corner(lip, side, low + 0.04),
                    corner(mouth, side, low + 0.0),
                    corner(mouth, side, high),
                    corner(brow, side, high),
                ]
                walls.append([(x + s * d, y, z) for x, y, z in outline])
            self.loft("Ceramic", walls, 0.006)
        self.loft("Ceramic", [quad(mouth, low - 0.02, high), quad(tail, low + 0.45, high - 0.12)], 0.012)
        inner = [(mouth[0] + d, mouth[1] + 0.9, mouth[2] - 0.9) for d in (-0.6, 0.5)]
        self.loft("Ink", [quad(row, low + skin + 0.01, high - skin) for row in inner])
        if not self.fine:
            return
        for i in range(3):
            t = 0.25 + 0.25 * i
            a = mix(corner(lip, 0, low + 0.075), corner(lip, 1, low + 0.075), t)
            b = mix(corner(mouth, 0, low + 0.06), corner(mouth, 1, low + 0.06), t)
            self.beam("Titanium", mix(a, b, 0.30), mix(a, b, 0.93), 0.05, 0.05, 0.005)
        for i in range(5):
            z = low + 0.16 + (high - low - 0.28) * i / 4
            x0, x1 = (s * across(v) for v in (mouth[1] + 1.2, mouth[2] - 1.2))
            y = along(mouth[0] - 0.9)
            self.beam("Titanium", (x0, y, z), (x1, y, z), 0.05, 0.018)


def box2(width, length, x=0.0, y=0.0):
    a, b = width / 2, length / 2
    return [(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)]


def circle(radius, count):
    return [(radius * cos(tau * i / count), radius * sin(tau * i / count)) for i in range(count)]


def measure(surface, region):
    """Mean breadth and length of a region in metres."""

    def run(points):
        return sum(dist(a, b) for a, b in zip(points, points[1:]))

    ticks = [i / 4 for i in range(5)]
    wide = sum(run([surface.place(*region(s, t)) for s in ticks]) for t in ticks) / 5
    return wide, sum(run([surface.place(*region(s, t)) for t in ticks]) for s in ticks) / 5


def density(surface, region, grain):
    w, h = measure(surface, region)
    return max(1, min(24, round(w / grain))), max(1, min(40, round(h / grain)))


def weather(paints, seed, flame=None, *, palette=None, trim=None):
    """Cool worn alloy, gunmetal and patchy GalSpan teal for one hull. Runs inside Blender.

    Palette selects steel, charcoal and enamel base colors. Trim overrides the pale inlays.
    Flame gives the pitch between exhausts and the height of their axis in metres. One tile of
    the light map spans that pitch, so its hot spot lands on every nozzle.
    """
    import bpy
    import numpy as np

    from .finishes import brushed, linear, rgb, texture

    steel, charcoal, enamel = palette or ("b9bbb9", "7c7f86", "1b6d88")
    size = 1024
    rng = np.random.default_rng(seed)
    fy, fx = np.meshgrid(np.fft.fftfreq(size) * size, np.fft.rfftfreq(size) * size, indexing="ij")

    def cloud(scale, power=1.6, stretch=1.0):
        """Seamless noise. A stretch above one draws it out along the second texture axis."""
        reach = np.hypot(fx, fy * stretch)
        gain = np.where(reach < scale, 0, 1 / np.maximum(reach, 1) ** power)
        field = np.fft.irfft2(np.fft.rfft2(rng.normal(size=(size, size))) * gain, s=(size, size))
        return ((field - field.mean()) / field.std())[:, :, None]

    def step(field, low, high):
        t = np.clip((field - low) / (high - low), 0, 1)
        return t * t * (3 - 2 * t)

    def blend(base, code, amount):
        return base * (1 - amount) + np.array(rgb(code)) * amount

    def swap(name, socket, values, color=True):
        """Replace a finish map, or add one where the stock finish has a plain value."""
        tree = paints[name].node_tree
        shader = tree.nodes["Principled BSDF"]
        if not shader.inputs[socket].is_linked:
            node = tree.nodes.new("ShaderNodeTexImage")
            node.image = texture(f"{name} wear", values, color=color)
            split = tree.nodes.new("ShaderNodeSeparateRGB")
            tree.links.new(node.outputs["Color"], split.inputs[0])
            tree.links.new(split.outputs["G"], shader.inputs["Roughness"])
            tree.links.new(split.outputs["B"], shader.inputs["Metallic"])
            return
        node = shader.inputs[socket].links[0].from_node
        while node.type != "TEX_IMAGE":
            node = node.inputs[0].links[0].from_node
        label, old = node.image.name, node.image
        old.name = label + " superseded"
        node.image = texture(label, values, color=color)
        bpy.data.images.remove(old)

    def surface(name, albedo, rough, metal):
        swap(name, "Base Color", albedo)
        swap(name, "Roughness", np.concatenate([rough * 0 + 1, rough, metal], axis=2), False)

    grit = brushed(size)
    mottle, drift = cloud(3, 1.5), cloud(2, 1.9)
    streak = cloud(5, 1.3, 6.0)
    fleck = cloud(24, 0.9)
    soot = step(0.55 * drift + 0.55 * mottle + 0.55 * streak, 0.2, 2.7)
    worn = step(cloud(5, 1.4) + 0.55 * fleck + 0.35 * streak, 1.7, 3.4)
    bright = step(cloud(18, 1.1) + 0.3 * grit, 1.7, 2.5)

    if palette:
        # Long oil runs collect in the coarse mottling and dull the exposed alloy.
        oil = step(cloud(9, 1.25, 12) + 0.7 * drift, 0.85, 2.8)
        soot = 1 - (1 - soot) * (1 - 0.68 * oil)
        streak = 1.45 * streak - 1.8 * oil

    # Pale armour: silver alloy, faint brown grime and rubbed highlights.
    pale = np.array(rgb(steel)) * (1 + 0.055 * mottle + 0.045 * streak + 0.035 * grit)
    pale = blend(blend(pale, "332f29" if palette else "5d5953", 0.42 * soot), "dfe2e1", 0.5 * bright)
    surface(
        "Ceramic",
        pale,
        0.42 + 0.045 * grit + 0.03 * mottle + 0.12 * soot - 0.10 * bright,
        0.72 - 0.25 * soot + 0.12 * bright,
    )
    # Outer plates: cooler, darker gunmetal with streaks of soot.
    gun = np.array(rgb(charcoal)) * (1 + 0.075 * mottle + 0.06 * streak + 0.05 * grit)
    gun = blend(blend(gun, "2f2e30", 0.45 * soot), "aab0b6", 0.5 * bright)
    surface(
        "Titanium",
        gun,
        0.44 + 0.055 * grit + 0.03 * mottle + 0.14 * soot - 0.12 * bright,
        0.80 - 0.25 * soot + 0.10 * bright,
    )
    # Teal enamel: sun-bleached clouds, dark oil and chips down to the alloy.
    bleach = step(0.6 * mottle + 0.45 * drift + 0.45 * fleck + 0.3 * streak, -0.6, 2.6)
    teal = np.array(rgb(enamel)) * (1 + 0.05 * grit + 0.06 * streak)
    teal = blend(blend(teal, "566c71" if palette else "5fa6bc", 0.6 * bleach), "192428" if palette else "0b3445", 0.6 * soot)
    teal = blend(teal, "a9b6b8", 0.8 * worn)
    surface(
        "Lagoon",
        teal,
        0.38 + 0.05 * grit + 0.05 * mottle + 0.12 * soot - 0.04 * worn,
        0.42 + 0.02 * grit + 0.38 * worn - 0.1 * soot,
    )
    for name, code, metallic, roughness in (
        ("Ink", "1d2126", 0.7, 0.5),
        ("Glass", "101a22", 0.4, 0.06),
        ("Pearl", trim or ("b3b3b6" if palette else "d6dad9"), 0.72 if trim else 0.45, 0.40),
    ):
        shader = paints[name].node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = roughness
    paints["Glass"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.52

    if flame:
        # White-hot core, amber body and a deep orange rim around each exhaust axis.
        pitch, height = flame
        v, u = (np.mgrid[:128, :128] + 0.5) / 128
        radius = np.hypot(u - 0.5, (v - height / pitch + 0.5) % 1 - 0.5)
        stops = [rgb(code) for code in ("ffe6a0", "ffb648", "ff7c14", "ee4a08", "a02404")]
        fire = np.stack([np.interp(radius, (0.03, 0.10, 0.20, 0.31, 0.42), c) for c in zip(*stops)], axis=2)
        swap("Signal", "Emission", fire)
        shader = paints["Signal"].node_tree.nodes["Principled BSDF"]
        shader.inputs["Emission Strength"].default_value = 4.6

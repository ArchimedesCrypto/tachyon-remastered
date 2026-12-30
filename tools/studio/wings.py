"""The Orion planform: port scythe, starboard delta with its boom, and the stern engine cluster.

Metres in the Blender frame. Templates use +X for port before assembly, with the bow at -Y. Heights come from small surface
functions so that raised panels, paint and seams follow the droop and rise of each wing.
"""

from math import cos, hypot, pi, sin, sqrt, tau
from random import Random

from .parts import axis_point

ROOT = 2.45  # Shoulder panel edge. Each side carries a different outer wing from here.
DELTA = [(ROOT, 2.36), (3.40, 1.62), (3.43, 0.56), (5.80, -1.62)]
CHORD = 0.19

# Matching inner and outer edges of the scythe, from the bow blade to the trailing corner.
SCYTHE = [
    ((0.04, -7.36), (0.06, -9.72)),
    ((0.46, -7.55), (0.35, -9.03)),
    ((1.04, -7.36), (0.94, -8.25)),
    ((1.75, -6.62), (2.04, -7.60)),
    ((2.42, -5.72), (3.08, -6.90)),
    ((2.74, -5.00), (4.02, -5.75)),
    ((2.91, -4.18), (4.57, -4.55)),
    ((2.93, -3.13), (4.75, -3.29)),
    ((2.50, -2.47), (5.26, -2.69)),
    ((2.47, -1.55), (5.34, -1.35)),
    ((2.47, 0.10), (5.27, -0.15)),
    ((2.47, 1.36), (5.10, 1.05)),
    ((2.47, 2.41), (4.62, 1.12)),
]

# y, outer x, inner x for the painted crescent on the scythe.
CRESCENT = [
    (-5.66, 3.34, 3.30),
    (-5.19, 3.70, 3.37),
    (-4.76, 3.96, 3.42),
    (-4.02, 4.32, 3.54),
    (-3.06, 4.56, 3.61),
    (-2.10, 4.66, 3.51),
    (-1.46, 4.63, 3.25),
    (-1.03, 4.55, 2.98),
    (-0.18, 4.27, 2.975),
    (0.46, 3.84, 2.975),
    (0.89, 3.39, 2.975),
    (1.10, 3.07, 2.975),
]


def clamp(v, low=0.0, high=1.0):
    return max(low, min(high, v))


def ease(v):
    v = clamp(v)
    return v * v * (3 - 2 * v)


def trace(table, at):
    """Interpolate rows keyed by their first value."""
    for a, b in zip(table, table[1:]):
        if at <= b[0]:
            break
    t = clamp((at - a[0]) / (b[0] - a[0]))
    return tuple(u + (v - u) * t for u, v in zip(a[1:], b[1:]))


def shoulder(x, y):
    """Upper skin of the two mirrored inner panels."""
    return 0.31 - 0.045 * abs(x) + 0.035 * (1 - ((y - 0.3) / 2.7) ** 2)


def under(x, y):
    return -0.17 + 0.13 * clamp((abs(x) - 0.82) / (ROOT - 0.82))


def port(x, y):
    """The scythe droops outboard and rises again toward the bow."""
    rise = 0.21 * ease((-1.6 - y) / 2.6) * clamp((x - 0.4) / 3.0)
    sweep = 0.20 - 0.05 * ease((x - 2.65) / 0.60)
    return 0.05 - 0.145 * max(0.0, x - ROOT) + rise + sweep * ease((-5.2 - y) / 2.6)


def blade_depth(x, y):
    # Thin the midspan from below, retaining full stock at the gun mount.
    taper = ease((x - 2.4) / 0.8) * ease((4.9 - x) / 0.65)
    return CHORD - 0.11 * ease((-y - 4.5) / 3) - 0.060 * taper * ease((y + 5) / 3)


def starboard(x, y):
    span = abs(x) - ROOT
    lift = (0.13 + 0.11 * ease(span / 0.95)) * ease((3.35 - span) / 0.94)
    chord = clamp((y + 2.33) / (trace(DELTA, abs(x))[0] + 2.33))
    return -0.11 - 0.125 * span + lift + 0.024 * 4 * chord * (1 - chord) - 0.02 * ease(span)


def skin(k, finish, rows, height, lift, depth, bevel=0, *, keep_span=False):
    """A closed sheet draped over a surface. Rows are equal runs of (x, y)."""
    if not k.fine and not keep_span and len(rows[0]) > 2:
        # Distant sheets keep their edges, and one middle line only on the wide panels.
        last = len(rows[0]) - 1
        rows = [[r[i] for i in ((0, (last + 1) // 2, last) if last > 2 else (0, last))] for r in rows]
    n = len(rows[0])
    m = len(rows)
    points = []
    for drop in (0, depth):
        points.extend((x, y, height(x, y) + lift - drop) for row in rows for x, y in row)
    faces = []
    for j in range(m - 1):
        for i in range(n - 1):
            a = j * n + i
            quad = (a, a + 1, a + n + 1, a + n)
            faces.append(quad)
            faces.append(tuple(q + n * m for q in reversed(quad)))
    rim = [*range(n), *(j * n + n - 1 for j in range(1, m))]
    rim += [*range(m * n - 2, (m - 1) * n - 1, -1), *(j * n for j in range(m - 2, 0, -1))]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        faces.append((b, a, a + n * m, b + n * m))
    k.raw(finish, points, faces, bevel)


def quad(a, b, c, d, rows=1, columns=1):
    """Grid rows between edge a-b and edge d-c."""
    grid = []
    for j in range(rows + 1):
        v = j / rows
        p = [u + (w - u) * v for u, w in zip(a, d)]
        q = [u + (w - u) * v for u, w in zip(b, c)]
        grid.append([tuple(u + (w - u) * i / columns for u, w in zip(p, q)) for i in range(columns + 1)])
    return grid


def seam(k, height, a, b, width=0.022, lift=0.048, finish="Ink", depth=0.03):
    """A dark expansion joint or a narrow painted line across a surface."""
    if not k.fine:
        return
    length = hypot(b[0] - a[0], b[1] - a[1])
    u, v = -(b[1] - a[1]) / length * width / 2, (b[0] - a[0]) / length * width / 2
    skin(
        k,
        finish,
        quad((a[0] + u, a[1] + v), (a[0] - u, a[1] - v), (b[0] - u, b[1] - v), (b[0] + u, b[1] + v), 4),
        height,
        lift,
        depth,
    )


def dagger(k, height, tip, tail, width, lift, finish="Pearl", rim=0.03):
    """A long pointed louver. A dark slot surrounds each blade."""
    (x, y), (u, v) = tip, tail
    for name, grow, up in (("Ink", rim, lift), (finish, 0, lift + 0.018)):
        w = width / 2 + grow
        skin(
            k,
            name,
            quad(
                (x - 0.012 - grow / 2, y - grow * 2),
                (x + 0.012 + grow / 2, y - grow * 2),
                (u + w, v + grow),
                (u - w, v + grow),
                5 if k.fine else 1,
            ),
            height,
            up,
            0.05,
        )


def edge(t):
    """Scythe edges at a fractional station. The open arc is smooth, the notches stay crisp."""
    i = min(int(t), len(SCYTHE) - 2)
    f = t - i
    out = []
    for side in (0, 1):
        b, c = SCYTHE[i][side], SCYTHE[i + 1][side]
        if 2 <= i <= 5:
            a, d = SCYTHE[i - 1][side], SCYTHE[i + 2][side]
            out.append(
                tuple(
                    0.5
                    * (
                        2 * q
                        + (r - p) * f
                        + (2 * p - 5 * q + 4 * r - w) * f**2
                        + (3 * q - p - 3 * r + w) * f**3
                    )
                    for p, q, r, w in zip(a, b, c, d)
                )
            )
        else:
            out.append(tuple(q + (r - q) * f for q, r in zip(b, c)))
    return out


def across(t, s):
    (x, y), (u, v) = edge(t)
    return x + (u - x) * s, y + (v - y) * s


def steps(start, end, fine):
    """Stations between two limits. Keep every authored notch."""
    n = 4 if fine else 1
    inside = [i / n for i in range(int(start * n) + 1, int(end * n) + 1) if start < i / n < end]
    return [start, *inside, end]


def panel(k, finish, t0, t1, s0, s1, lift=0.04, depth=0.05, gap=0.014, bevel=0.008):
    rows = []
    span = [edge((t0 + t1) / 2)[0], edge((t0 + t1) / 2)[1]]
    width = hypot(span[1][0] - span[0][0], span[1][1] - span[0][1])
    a, b = across(t0, 0.5), across(t1, 0.5)
    shift = gap * (t1 - t0) / max(0.2, hypot(b[0] - a[0], b[1] - a[1]))
    for t in steps(t0 + shift, t1 - shift, k.fine):
        rows.append(
            [across(t, s0 + gap / width + (s1 - s0 - 2 * gap / width) * i / 3) for i in range(4)]
        )
    skin(k, finish, rows, port, lift, depth, bevel)


def crown(k, finish, rows, bevel):
    """Aerofoil sections with a thin chamfered lip on both edges."""
    rings = []
    for (a, b), height, chord in rows:
        width = hypot(b[0] - a[0], b[1] - a[1])
        lip = min(0.3, 0.09 / width)

        def at(s, drop):
            x, y = a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s
            if height is port:
                drop *= blade_depth(x, y) / CHORD
            return x, y, height(x, y) - drop

        rings.append(
            [
                at(0, 0.075),
                at(lip, 0),
                at(0.5, 0),
                at(1 - lip, 0),
                at(1, 0.075),
                at(1, chord - 0.05),
                at(1 - lip, chord),
                at(0.5, chord),
                at(lip, chord),
                at(0, chord - 0.05),
            ]
        )
    k.loft(finish, rings, bevel)


def wear(k, height, spot, count, seed, finish="Ink", lift=0.044, long=0.26):
    """Fine scuffs and soot drawn along the airflow. The seed keeps every rebuild identical."""
    if not k.fine:
        return
    rng = Random(seed)
    for _ in range(count):
        x, y = spot(rng.random(), rng.random())
        length = 0.03 + rng.random() ** 2 * long
        width = 0.0008 + rng.random() ** 2 * 0.0026
        lean = rng.uniform(-0.12, 0.12) * length
        shape = [
            (x, y),
            (x + width, y + length * 0.3),
            (x + lean, y + length),
            (x - width, y + length * 0.4),
        ]
        k.loft(finish, [[(u, v, height(u, v) + lift + d) for u, v in shape] for d in (-0.012, 0.001)])


def barrel(k, x, z, root, muzzle, radius):
    """A slim cannon with a dark sleeve. The muzzle faces the bow."""
    middle = (root + muzzle) / 2
    k.drum("Ink", (x, middle, z), radius, root - muzzle, "y", 0.004, 16)
    k.ring("Titanium", (x, muzzle + 0.09, z), radius * 1.42, radius * 0.8, 0.17, "y", 0.005, 16)
    k.drum("Titanium", (x, root - 0.12, z), radius * 1.75, 0.34, "y", 0.01, 16)
    if k.fine:
        for i in range(4):
            k.ring(
                "Ink", (x, root - 0.38 - 0.07 * i, z), radius * 1.36, radius * 0.9, 0.03, "y", 0.003, 16
            )


def inner(k, s):
    """Mirrored shoulder panel, with a raked open intake ahead of the main box."""
    k.group = "06 Shoulders"

    def flip(rows):
        return [[(s * x, y) for x, y in row] for row in rows]

    def frame(y0, y1, inset):
        a, b = 0.82 + inset, ROOT + 0.02 - inset
        top = [shoulder(x, y1) - inset * 1.1 for x in (a, b)]
        return [
            (s * a, y1, top[0]),
            (s * (b - 0.06), y1, top[1]),
            (s * b, y1, top[1] - 0.05),
            (s * b, y0, under(b, y0) + inset * 0.8),
            (s * a, y0, under(a, y0) + inset * 0.8),
        ]

    # The lower lip leads the upper by half a metre, exposing the vanes from above.
    k.loft(
        "Titanium",
        [
            frame(-2.47, -1.92, 0),
            frame(-1.1, -1.1, 0),
            frame(-1.12, -1.12, 0.07),
            frame(-2.44, -1.9, 0.07),
        ],
        0.014,
        loop=True,
    )
    k.box("Ink", (s * 1.64, -1.16, 0.03), (1.54, 0.12, 0.33))
    outline = [(0.82, -1.11), (0.82, 3.05), (1.50, 2.97), (ROOT + 0.02, 2.41), (ROOT + 0.02, -1.11)]
    k.loft(
        "Titanium",
        [[(s * x, y, shoulder(x, y) if high else under(x, y)) for x, y in outline] for high in (False, True)],
        0.012,
    )
    for i in range(4):
        x = 1.10 + i * 0.34
        # Triangular vanes sit well inside the mouth.
        k.loft(
            "Titanium",
            [
                [
                    (s * (x + d), y, max(z, under(x, y) + 0.025))
                    for y, z in ((-2.3, -0.12), (-1.2, -0.12), (-1.2, 0.17), (-1.78, 0.17))
                ]
                for d in (-0.014, 0.014)
            ],
            0.003,
        )
    # Rear intake grille under the trailing edge.
    a, b = (1.60, 2.905), (2.36, 2.47)
    k.beam("Ink", (s * a[0], a[1], 0.015), (s * b[0], b[1], 0.005), 0.08, 0.24, 0.006)
    if k.fine:
        for i in range(5):
            u = 0.08 + i * 0.21
            x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
            k.beam("Titanium", (s * x, y + 0.038, -0.09), (s * x, y + 0.038, 0.12), 0.018, 0.022)

    # Dark substrate, then steel panels with open expansion gaps.
    skin(
        k,
        "Ink",
        flip(quad((0.84, -1.80), (2.40, -1.80), (2.40, 2.32), (0.84, 2.95), 4, 3)),
        shoulder,
        0.010,
        0.05,
    )
    for (x0, x1), (y0, y1) in (
        ((0.84, 2.42), (-1.87, -1.55)),
        ((0.84, 2.42), (-1.525, 0.56)),
        ((0.84, 2.15), (0.585, 2.24)),
        ((2.175, 2.42), (0.585, 2.24)),
    ):
        skin(
            k,
            "Ink" if x0 > 2 else "Titanium",
            flip(quad((x0, y0), (x1, y0), (x1, y1), (x0, y1), 2, 3)),
            shoulder,
            0.036,
            0.05,
            0.009,
        )
    skin(
        k,
        "Titanium",
        flip(quad((0.84, 2.265), (2.42, 2.265), (2.42, 2.40), (0.84, 2.99), 1, 3)),
        shoulder,
        0.036,
        0.05,
        0.009,
    )
    # Teal sweeps around the round hatch and narrows toward the stern.
    n = 24 if k.fine else 6
    divisions = 6 if k.fine else 3
    columns = []
    limit = [(0.0, 2.42), (1.60, 2.42), (1.66, 2.27), (2.03, 1.28), (2.26, 0.54), (2.34, 0.10)]
    for i in range(n + 1):
        x = 0.62 + (2.32 - 0.62) * i / n
        near = -0.42 + sqrt(max(0.0, 0.62**2 - (x - 1.80) ** 2)) if x > 1.20 else -0.42 - 1.65 * (1.20 - x)
        far = max(near + 0.04, trace(limit, x)[0])
        columns.append([(s * x, near + (far - near) * j / divisions) for j in range(divisions + 1)])
    skin(k, "Lagoon", columns, shoulder, 0.046, 0.045, 0.004)
    hatch(k, s * 1.74, -0.53, shoulder(1.74, -0.53) + 0.036)
    if not k.fine:
        return
    seam(k, shoulder, (s * 1.01, -1.42), (s * 1.15, 0.48), 0.021, 0.048)
    seam(k, shoulder, (s * 1.18, 0.572), (s * 2.24, 0.572), 0.02, 0.05)
    seam(k, shoulder, (s * 1.93, 0.60), (s * 1.93, 1.48), 0.012, 0.05)
    seam(k, shoulder, (s * 1.46, 0.25), (s * 1.46, 2.25), 0.012, 0.05)
    seam(k, shoulder, (s * 2.05, -1.52), (s * 2.05, -0.98), 0.012, 0.04)
    seam(k, shoulder, (s * 1.40, -1.52), (s * 1.40, -1.02), 0.012, 0.04)
    seam(k, shoulder, (s * 2.12, -0.53), (s * 2.41, -0.53), 0.012, 0.04)
    wear(
        k,
        shoulder,
        lambda u, v: (s * (1.1 + (1.05 - 0.6 * v) * u), 0.35 + 1.6 * v),
        26,
        71 + s,
        "Titanium",
        0.047,
        0.2,
    )
    for x, y in (
        (0.98, -1.71),
        (1.55, -1.71),
        (2.31, -1.71),
        (2.31, -1.40),
        (2.31, 0.42),
        (2.30, 0.72),
        (2.30, 2.1),
    ):
        bolt(k, s * x, y, shoulder(x, y) + 0.037)
    for i in range(5):
        k.box(
            "Ink", (s * (1.02 + i * 0.07), -1.71, shoulder(1.1, 0) + 0.036), (0.032, 0.16, 0.012), 0.002
        )
    for i in range(3):
        k.box("Ink", (s * 2.30, 1.10 + i * 0.09, shoulder(2.3, 0) + 0.037), (0.14, 0.04, 0.012), 0.002)


def bolt(k, x, y, z):
    k.drum("Ink", (x, y, z), 0.026, 0.012, count=12)
    k.drum("Titanium", (x, y, z + 0.004), 0.018, 0.012, bevel=0.003, count=12)


def hatch(k, x, y, z):
    """The round teal access cover between two dark latch arcs."""
    k.drum("Lagoon", (x, y, z), 0.255, 0.044, bevel=0.010, count=40)
    count = 12 if k.fine else 4
    for start in (0.18, 1.18):
        rings = []
        for i in range(count + 1):
            a = pi * (start + 0.64 * i / count)
            c, d = cos(a), sin(a)
            rings.append(
                [
                    (x + r * c, y + r * d, z + h)
                    for r, h in ((0.29, -0.01), (0.385, -0.01), (0.385, 0.02), (0.29, 0.02))
                ]
            )
        k.loft("Ink", rings, 0.004)
        if k.fine:
            for i in range(5):
                a = pi * (start + 0.08 + 0.12 * i)
                k.box(
                    "Titanium",
                    (x + 0.337 * cos(a), y + 0.337 * sin(a), z + 0.021),
                    (0.05, 0.02, 0.014),
                    0.003,
                    a,
                )
    if k.fine:
        k.ring("Ink", (x, y, z + 0.021), 0.182, 0.170, 0.008, count=40)
        k.box("Ink", (x, y, z + 0.022), (0.30, 0.016, 0.008))
        for i in range(8):
            a = tau * i / 8
            k.drum(
                "Titanium", (x + 0.215 * cos(a), y + 0.215 * sin(a), z + 0.022), 0.012, 0.01, count=10
            )


def scythe(k):
    k.group = "07 Port scythe"
    stations = steps(0, len(SCYTHE) - 1, k.fine)
    crown(k, "Titanium", [(edge(t), port, CHORD) for t in stations], 0.010)
    # A continuous dark substrate shows between the steel plates.
    skin(
        k,
        "Ink",
        [[across(t, 0.07 + 0.86 * i / 4) for i in range(5)] for t in steps(0.12, 11.85, k.fine)],
        port,
        0.010,
        0.05,
    )
    for t0, t1, cuts in (
        (0.15, 1.55, (0.08, 0.92)),
        (1.55, 2.75, (0.08, 0.92)),
        (2.75, 3.70, (0.08, 0.55, 0.92)),
        (3.70, 4.80, (0.08, 0.34, 0.92)),
        (4.80, 5.85, (0.08, 0.92)),
        (5.85, 7.0, (0.08, 0.30, 0.93)),
        (7.0, 8.0, (0.07, 0.93)),
        (8.0, 9.35, (0.05, 0.20, 0.80, 0.96)),
        (9.35, 10.55, (0.05, 0.20, 0.80, 0.96)),
        (10.55, 11.86, (0.05, 0.20, 0.62, 0.95)),
    ):
        for a, b in zip(cuts, cuts[1:]):
            panel(k, "Titanium", t0, t1, a, b)
    rows = [
        [(outer + (near - outer) * i / 6, y) for i in range(7)]
        for y, outer, near in (
            [(-5.66 + 6.76 * i / 40, *trace(CRESCENT, -5.66 + 6.76 * i / 40)) for i in range(41)]
            if k.fine
            else CRESCENT
        )
    ]
    # Coarse distant plates need more clearance below the paint.
    clear = 0 if k.fine else 0.02
    skin(k, "Lagoon", rows, port, 0.050 + clear, 0.045 + clear, 0.004)
    for fraction, tip in ((0.78, -3.56), (0.48, -2.26), (0.18, -1.42)):
        outer, inner_edge = trace(CRESCENT, tip)
        start = inner_edge + fraction * (outer - inner_edge)
        outer, inner_edge = trace(CRESCENT, -0.36)
        end = inner_edge + fraction * (outer - inner_edge)
        dagger(k, port, (start, tip), (end, -0.36), 0.15, 0.059 + clear, rim=0.014)

    # Outboard mechanical bay, half open above the underslung gun.
    bay = quad((4.80, -0.82), (5.14, -0.82), (5.04, 0.56), (4.78, 0.56), 3, 1)
    skin(k, "Ink", bay, port, 0.050, 0.05, 0.008)
    if k.fine:
        for i in range(9):
            y = -0.72 + i * 0.145
            seam(k, port, (4.83, y), (5.07 - i * 0.008, y), 0.05, 0.066, "Titanium")
        for a, b in (
            ((2.98, -0.02), (4.18, -0.02)),
            ((3.61, -3.10), (4.55, -3.10)),
            ((3.46, -4.55), (4.05, -4.55)),
        ):
            seam(k, port, a, b, 0.018, 0.054)
        seam(k, port, (4.45, -3.0), (4.52, -1.5), 0.012, 0.054)
        seam(k, port, (3.10, -0.15), (3.10, 0.92), 0.012, 0.054)
        for y in (-2.0, -1.2, -0.4, 0.4, 1.2, 1.95):
            k.box("Ink", (2.62, y, port(2.62, y) + 0.040), (0.10, 0.22, 0.014), 0.003)
            k.box("Titanium", (2.62, y, port(2.62, y) + 0.046), (0.05, 0.15, 0.016), 0.004)
        for t, s in (
            (1.3, 0.2),
            (1.3, 0.8),
            (2.6, 0.2),
            (2.6, 0.8),
            (3.55, 0.16),
            (3.55, 0.84),
            (4.95, 0.86),
            (5.7, 0.86),
            (7.15, 0.86),
            (11.0, 0.88),
            (10.7, 0.88),
        ):
            x, y = across(t, s)
            bolt(k, x, y, port(x, y) + 0.041)
        for t, s0, s1 in (
            (3.05, 0.62, 0.86),
            (3.15, 0.62, 0.86),
            (3.25, 0.62, 0.86),
            (2.0, 0.3, 0.7),
            (6.3, 0.10, 0.24),
            (6.42, 0.10, 0.24),
        ):
            seam(k, port, across(t, s0), across(t, s1), 0.028, 0.050)

    wear(k, port, lambda u, v: across(0.6 + 5.2 * u, 0.12 + 0.72 * v), 18, 41)
    wear(k, port, lambda u, v: across(8.2 + 2.6 * u, 0.24 + 0.62 * v), 14, 43, lift=0.046)

    def paint(u, v):
        y = -5.3 + 6.0 * u
        outer, near = trace(CRESCENT, y)
        return outer + (near - outer) * (0.03 + 0.94 * (v**3 if u > 0.5 else 1 - v**3)), y

    wear(k, port, paint, 60, 47, "Titanium", 0.052, 0.18)

    k.group = "08 Bow blade"

    def slab(finish, rows, bevel):
        k.loft(
            finish,
            [
                [
                    (x, y, z)
                    for x, z in (
                        (c - w, low + 0.05),
                        (c - w * 0.5, low),
                        (c + w * 0.5, low),
                        (c + w, low + 0.05),
                        (c + w, high - 0.05),
                        (c + w * 0.5, high),
                        (c - w * 0.5, high),
                        (c - w, high - 0.05),
                    )
                ]
                for y, c, w, low, high in rows
            ],
            bevel,
        )

    # The upright blade carries two stacked barrels. Its lower half runs further forward.
    slab(
        "Titanium",
        [
            (-7.24, 0, 0.055, 0.05, 0.32),
            (-7.42, 0, 0.09, 0.06, 0.37),
            (-9.0, 0, 0.10, 0.15, 0.42),
            (-9.82, 0, 0.09, 0.18, 0.47),
            (-10.06, 0, 0.055, 0.24, 0.47),
        ],
        0.010,
    )
    slab(
        "Titanium",
        [
            (-7.40, 0, 0.07, 0.055, 0.2),
            (-9.0, 0, 0.11, 0.005, 0.22),
            (-10.30, 0, 0.10, 0.043, 0.26),
            (-10.78, 0, 0.055, 0.03, 0.20),
        ],
        0.010,
    )
    slab(
        "Ink",
        [(-7.60, 0, 0.102, 0.12, 0.27), (-9.0, 0, 0.116, 0.10, 0.31), (-10.12, 0, 0.106, 0.10, 0.24)],
        0.004,
    )
    barrel(k, 0, 0.35, -9.90, -11.16, 0.034)
    barrel(k, 0, 0.11, -10.60, -11.62, 0.034)
    if k.fine:
        for side in (-1, 1):
            for i in range(11):
                y = -7.86 - i * 0.2
                k.box("Titanium", (side * 0.111, y, 0.185), (0.022, 0.10 + 0.05 * (i % 3), 0.10), 0.004)
            k.box("Ink", (side * 0.105, -10.42, 0.115), (0.016, 0.34, 0.05), 0.003)

    k.group = "09 Port gun"
    rows = []
    for y, x, w, drop in (
        (-2.62, 5.03, 0.09, 0.14),
        (-2.30, 5.02, 0.17, 0.26),
        (0.10, 4.94, 0.19, 0.30),
        (0.98, 4.86, 0.13, 0.16),
    ):
        z = port(x, y) - CHORD
        rows.append((y, w, z - drop + 0.03, z + 0.05, x))
    k.shell("Titanium", rows, 0.014)
    k.shell("Ink", [(y, w + 0.012, z + 0.07, z + 0.16, x) for y, w, z, _, x in rows[1:3]], 0.008)
    barrel(k, 5.05, -0.40, -2.45, -3.98, 0.034)


def delta(k):
    """Starboard side: straight trapezoid, square shoulder nacelle and the hanging tip boom."""
    k.group = "10 Starboard delta"
    rows = []
    for radius in (ROOT, 3.40, 3.43, 4.86, 5.36, 5.80):
        x = -radius
        t = (radius - ROOT) / (5.80 - ROOT)
        aft = trace(DELTA, radius)[0]
        rows.append((((x, -2.33), (x, aft)), starboard, 0.17 - 0.03 * t))
    crown(k, "Titanium", rows, 0.010)
    skin(
        k,
        "Ink",
        quad((-2.50, -2.22), (-5.66, -2.22), (-5.66, -1.74), (-3.50, 0.28), 3, 3),
        starboard,
        0.010,
        0.05,
    )
    for a, b, c, d in (
        ((-3.40, -2.24), (-4.44, -2.24), (-4.44, -1.50), (-3.40, -1.50)),
        ((-4.47, -2.24), (-5.66, -2.24), (-5.66, -1.72), (-4.47, -1.50)),
        ((-3.40, -1.47), (-4.44, -1.47), (-4.44, -0.56), (-3.40, 0.36)),
        ((-4.47, -1.47), (-5.42, -1.47), (-5.30, -1.40), (-4.47, -0.60)),
    ):
        skin(k, "Titanium", quad(a, b, c, d, 2, 2), starboard, 0.038, 0.05, 0.009, keep_span=True)
    skin(
        k,
        "Ink",
        quad((-2.52, -2.02), (-3.34, -2.02), (-3.34, -0.45), (-2.52, -0.45), 2, 1),
        starboard,
        0.024,
        0.05,
        0.004,
    )
    if k.fine:
        wear(
            k, starboard, lambda u, v: (-3.45 - 2.08 * u, -2.23 + 0.05 * v), 24, 184, "Titanium", 0.041, 0.12
        )
        for i in range(7):
            y = -1.88 + i * 0.19
            seam(k, starboard, (-2.62, y), (-3.24, y), 0.075, 0.040, "Titanium", 0.03)
        seam(k, starboard, (-3.62, -2.2), (-3.62, 0.1), 0.012, 0.042)
        seam(k, starboard, (-4.0, -1.45), (-4.40, -0.95), 0.012, 0.042)
        for x, y in (
            (-3.50, -2.12),
            (-4.34, -2.12),
            (-4.57, -2.12),
            (-5.55, -2.12),
            (-3.50, -1.62),
            (-4.34, -1.62),
            (-4.57, -1.62),
            (-5.5, -1.80),
            (-3.5, 0.0),
            (-4.34, -0.78),
        ):
            bolt(k, x, y, starboard(x, y) + 0.039)
        for i in range(3):
            seam(k, starboard, (-4.75, -2.05 + 0.07 * i), (-5.2, -2.05 + 0.07 * i), 0.03, 0.046)

    k.group = "11 Shoulder nacelle"

    def mouth(y, a, b, c, d, low, high, inset=0, rake=0.05):
        """Inner foot, inner roof, outer roof and outer foot. The inner foot leads the opening."""
        return [
            (-a - inset, y + rake, low + 0.205 + inset),
            (-b - inset, y, high - inset),
            (-c + inset, y, high - inset),
            (-d + inset, y + 0.02, low + 0.23 + inset),
        ]

    k.loft(
        "Titanium",
        [
            mouth(-0.52, 2.62, 2.70, 3.17, 3.26, -0.30, 0.615, 0, -0.42),
            mouth(0.6, 2.60, 2.72, 3.20, 3.38, -0.34, 0.57),
            mouth(1.52, 2.55, 2.81, 3.15, 3.42, -0.36, 0.40),
            mouth(1.40, 2.65, 2.77, 3.16, 3.30, -0.30, 0.30),
            mouth(-0.50, 2.62, 2.70, 3.17, 3.26, -0.30, 0.615, 0.05, -0.40),
        ],
        0.016,
        loop=True,
    )
    k.loft("Ink", [mouth(y, 2.64, 2.72, 3.17, 3.28, -0.32, 0.42, 0.03) for y in (0.05, 1.45)])
    # An oblique rear shoulder closes the duct along the swept trailing edge.
    k.loft(
        "Titanium",
        [
            [(-2.55, 1.50, -0.14), (-2.77, 1.48, 0.38), (-3.19, 1.48, 0.39), (-3.47, 1.50, -0.14)],
            [(-2.53, 2.38, -0.12), (-2.70, 2.02, 0.08), (-3.12, 1.76, 0.08), (-3.48, 1.60, -0.12)],
        ],
        0.014,
    )
    for i in range(3):
        k.box("Ink", (-2.94, 0.18 + i * 0.52, 0.591 - i * 0.038), (0.36, 0.028, 0.02))
    if k.fine:
        k.beam("Ink", (-2.73, -0.49, 0.485), (-3.14, -0.49, 0.485), 0.045, 0.026)
        for i in range(5):
            k.box("Titanium", (-2.94, -0.15, 0.06 + i * 0.09), (0.44, 0.10, 0.022), 0.004)
        for i in range(6):
            k.box("Ink", (-2.94, 0.80 + i * 0.065, 0.540 - i * 0.008), (0.24, 0.030, 0.014), 0.002)
        for y in (-0.36, 0.06, 0.36, 1.10):
            for x in (-2.78, -3.09):
                bolt(k, x, y, trace([(-0.52, 0.615), (0.6, 0.57), (1.52, 0.40)], y)[0] + 0.002)
        k.beam("Ink", (-3.245, -0.2, 0.18), (-3.290, 1.2, 0.12), 0.03, 0.025, 0.004)
        k.beam("Ink", (-3.275, -0.2, -0.02), (-3.375, 1.2, -0.08), 0.03, 0.025, 0.004)

    boom(k)


def boom(k):
    """Pointed teal tip boom above a dark weapon keel, hung upright on the delta tip."""
    k.group = "12 Tip boom"
    x = -6.0

    def pod(finish, rows, bevel=0.014):
        rings = []
        for y, w, low, high, *cant in rows:
            tilt = cant[0] if cant else 0.0
            z = high - low
            rings.append(
                [
                    (x + u - tilt * v, y, low + z * v)
                    for u, v in (
                        (-w * 0.72, 0),
                        (w * 0.72, 0),
                        (w, 0.30),
                        (w, 0.66),
                        (w * 0.50, 1),
                        (-w * 0.50, 1),
                        (-w, 0.66),
                        (-w, 0.30),
                    )
                ]
            )
        k.loft(finish, rings, bevel)

    pod(
        "Titanium",
        [
            (-3.66, 0.035, -0.20, -0.08),
            (-3.45, 0.11, -0.27, 0.02),
            (-3.0, 0.215, -0.42, 0.12),
            (-2.70, 0.238, -0.46, 0.155),
        ],
    )
    pod(
        "Lagoon",
        [
            (-2.68, 0.240, -0.46, 0.158),
            (-2.0, 0.258, -0.52, 0.14),
            (-1.1, 0.245, -0.56, 0.10),
            (-0.45, 0.185, -0.56, 0.00),
            (0.02, 0.115, -0.54, -0.14),
            (0.75, 0.085, -0.54, -0.30),
            (1.53, 0.022, -0.53, -0.47),
        ],
    )
    pod("Ink", [(-2.715, 0.232, -0.45, 0.148), (-2.665, 0.232, -0.45, 0.148)], 0)
    pod(
        "Ink",
        [
            (-3.40, 0.15, -0.49, -0.22),
            (-3.1, 0.195, -0.60, -0.28),
            (-1.72, 0.215, -0.94, -0.36),
            (-0.55, 0.200, -1.00, -0.44),
            (-0.22, 0.13, -0.92, -0.50),
        ],
        0.012,
    )
    barrel(k, x + 0.09, -0.40, -3.22, -4.32, 0.034)
    k.box("Signal", (x, -0.205, -0.74), (0.10, 0.02, 0.05), 0.004)
    if k.fine:
        for i in range(12):
            y = -2.9 + i * 0.17
            for side in (-1, 1):
                k.box("Titanium", (x + side * 0.236, y, -0.60 - i * 0.012), (0.024, 0.07, 0.17), 0.004)
        for side in (-1, 1):
            for y in (-2.05, -1.2):
                k.box("Ink", (x + side * 0.252, y, -0.20), (0.016, 0.016, 0.24))
            k.beam(
                "Ink", (x + side * 0.257, -2.5, -0.14), (x + side * 0.250, -0.95, -0.16), 0.012, 0.014
            )
            k.beam(
                "Titanium", (x + side * 0.10, 0.10, -0.33), (x + side * 0.050, 1.10, -0.44), 0.010, 0.012
            )
        k.box("Ink", (x, -1.55, 0.120), (0.13, 0.62, 0.03), 0.008)
        for i in range(5):
            k.box("Titanium", (x, -1.77 + i * 0.11, 0.128), (0.09, 0.05, 0.03), 0.005)
    # The delta tip carries the boom in a short clamp.
    k.box("Titanium", (x + 0.27, -1.96, -0.47), (0.16, 0.86, 0.26), 0.03)
    k.box("Ink", (x + 0.33, -1.96, -0.47), (0.05, 0.92, 0.18), 0.01)


def drive(k):
    """Two primary bells side by side, with two smaller bells below and outboard."""
    k.group = "05 Engines"
    for s in (-1, 1):
        for x, z, r, end in ((0.375, 0.02, 0.325, 6.75), (0.675, -0.385, 0.170, 6.25)):
            x *= s
            n = 48 if r > 0.2 else 32
            p = (x, end, z)
            q = r / 0.325
            # A flared outer bell, a dark lip and a visibly deep throat.
            k.lathe(
                "Titanium",
                p,
                "y",
                [
                    (-1.55 * q, r * 0.80),
                    (-0.95 * q, r * 1.02),
                    (-0.42 * q, r * 1.10),
                    (-0.03, r * 0.99),
                    (-0.03, r * 0.88),
                    (-0.50 * q, r * 0.93),
                    (-1.55 * q, r * 0.66),
                ],
                n,
                0.006,
            )
            k.ring("Ink", (x, end - 0.03, z), r * 1.0, r * 0.85, 0.06, "y", 0.006, n)
            k.lathe(
                "Ink",
                p,
                "y",
                [(-0.09, r * 0.885), (-0.09, r * 0.82), (-0.62 * q, r * 0.62), (-0.62 * q, r * 0.90)],
                n,
                0.003,
            )
            k.drum("Ink", (x, end - 0.60 * q, z), r * 0.70, 0.05 * q, "y", 0, n)
            if k.fine:
                k.ring("Copper", (x, end - 0.54 * q, z), r * 0.665, r * 0.58, 0.05 * q, "y", 0.004, n)
                k.lathe(
                    "Ink",
                    (x, end - 0.55 * q, z),
                    "y",
                    [(0, r * 0.25), (0.20 * q, r * 0.05)],
                    24,
                    0.003,
                    False,
                )
                k.ring("Titanium", (x, end - 0.30 * q, z), r * 0.735, r * 0.69, 0.020 * q, "y", 0, n)
                petals = 20 if r > 0.2 else 12
                for i in range(petals):
                    a = tau * (i + 0.5) / petals
                    c, d = cos(a), sin(a)
                    k.beam(
                        "Ink",
                        axis_point(p, "y", r * 1.092 * c, r * 1.092 * d, -0.42 * q),
                        axis_point(p, "y", r * 0.992 * c, r * 0.992 * d, -0.055),
                        0.018 * q,
                        0.018 * q,
                    )
                    k.beam(
                        "Titanium",
                        axis_point(p, "y", r * 0.80 * c, r * 0.80 * d, -0.13),
                        axis_point(p, "y", r * 0.66 * c, r * 0.66 * d, -0.52 * q),
                        0.034 * q,
                        0.020 * q,
                        0.003,
                    )
                k.ring("Ink", (x, end - 0.47 * q, z), r * 1.135, r * 1.03, 0.045 * q, "y", 0.004, n)
                k.ring("Ink", (x, end - 0.90 * q, z), r * 1.06, r * 0.95, 0.045 * q, "y", 0.004, n)
